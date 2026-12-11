"""AST import-boundary and single-writer enforcement tests (ADR-001).

Enforces two architectural invariants across `src/couriertrack/`:
1. Import boundaries: domain modules (`orders`, `couriers`, `tracking`, `web`)
   may only import `couriertrack.shared.*`, their own package, or public port
   interfaces (`couriertrack.<other_domain>.ports`).
2. Single-writer rule: `update_if_version()` may ONLY be called from
   `src/couriertrack/tracking/engine.py`.
"""

import ast
from pathlib import Path

SRC_ROOT = Path(__file__).resolve().parents[2] / "src" / "couriertrack"
DOMAIN_MODULES = {"orders", "couriers", "tracking", "web"}
SHARED_MODULE = "shared"
ALLOWED_UPDATE_CALLERS = {"tracking/engine.py"}


def _resolve_package_parts(file_path: Path, src_root: Path) -> list[str]:
    """Return the package path components for `file_path` (preserving `__init__.py` packages)."""
    rel = file_path.relative_to(src_root)
    parts = list(rel.with_suffix("").parts)
    if parts[-1] == "__init__":
        return ["couriertrack", *parts[:-1]]
    return ["couriertrack", *parts[:-1]]


def _resolve_relative_import(package_parts: list[str], node: ast.ImportFrom) -> str:
    up = node.level - 1
    if up > len(package_parts):
        return ""
    base = package_parts[: len(package_parts) - up]
    if node.module:
        base.extend(node.module.split("."))
    return ".".join(base)


class _ImportVisitor(ast.NodeVisitor):
    """Collect `(lineno, target_module, is_inside_function)` across an AST."""

    def __init__(self, package_parts: list[str]) -> None:
        self._package_parts = package_parts
        self._function_depth = 0
        self.imports: list[tuple[int, str, bool]] = []

    def visit_FunctionDef(self, node: ast.FunctionDef) -> None:
        self._function_depth += 1
        self.generic_visit(node)
        self._function_depth -= 1

    def visit_AsyncFunctionDef(self, node: ast.AsyncFunctionDef) -> None:
        self._function_depth += 1
        self.generic_visit(node)
        self._function_depth -= 1

    def visit_Import(self, node: ast.Import) -> None:
        in_func = self._function_depth > 0
        for alias in node.names:
            self.imports.append((node.lineno, alias.name, in_func))

    def visit_ImportFrom(self, node: ast.ImportFrom) -> None:
        in_func = self._function_depth > 0
        target = (
            _resolve_relative_import(self._package_parts, node)
            if node.level > 0
            else (node.module or "")
        )
        if target:
            self.imports.append((node.lineno, target, in_func))
            for alias in node.names:
                self.imports.append((node.lineno, f"{target}.{alias.name}", in_func))


def _iter_imported_targets(file_path: Path, src_root: Path) -> list[tuple[int, str, bool]]:
    tree = ast.parse(file_path.read_text(encoding="utf-8"), filename=str(file_path))
    visitor = _ImportVisitor(_resolve_package_parts(file_path, src_root))
    visitor.visit(tree)
    return visitor.imports


def _check_violation(
    owner: str,
    rel_file: str,
    lineno: int,
    target: str,
    is_inside_function: bool,
) -> str | None:
    if not target.startswith("couriertrack."):
        return None

    parts = target.split(".")
    if len(parts) < 2:
        return None
    target_pkg = parts[1]

    # Composition root (`couriertrack.main`) wires routers and exception handlers.
    if owner == "main":
        return None

    # `shared/dependencies.py` is the DI composition factory:
    # - top-level imports from `*.ports` are allowed for return-type annotations
    # - concrete domain implementations may only be imported lazily inside functions
    if owner == SHARED_MODULE:
        if target_pkg in DOMAIN_MODULES:
            is_port = len(parts) >= 3 and parts[2] == "ports"
            if rel_file == "shared/dependencies.py" and (is_port or is_inside_function):
                return None
            return f"{rel_file}:{lineno} -> shared cannot import '{target}'"
        return None

    # Domain modules (`orders`, `couriers`, `tracking`, `web`)
    if owner in DOMAIN_MODULES and target_pkg in DOMAIN_MODULES and target_pkg != owner:
        if len(parts) >= 3 and parts[2] == "ports":
            return None
        return (
            f"{rel_file}:{lineno} -> '{owner}' cannot import '{target}' "
            f"(only 'couriertrack.{target_pkg}.ports' is allowed)"
        )

    return None


def find_boundary_violations(src_root: Path) -> list[str]:
    violations: list[str] = []

    for py_file in sorted(src_root.rglob("*.py")):
        rel = py_file.relative_to(src_root)
        rel_str = rel.as_posix()
        owner = "main" if len(rel.parts) == 1 else rel.parts[0]

        for lineno, target, is_inside_function in _iter_imported_targets(py_file, src_root):
            violation = _check_violation(owner, rel_str, lineno, target, is_inside_function)
            if violation is not None:
                violations.append(violation)

    return violations


def test_module_boundaries_are_respected() -> None:
    violations = find_boundary_violations(SRC_ROOT)
    assert not violations, "ADR-001 module boundary violations found:\n" + "\n".join(violations)


def test_only_tracking_engine_calls_update_if_version() -> None:
    """ADR-001 single-writer rule: only `tracking/engine.py` may call `update_if_version()`."""
    unauthorized_calls: list[str] = []

    for py_file in sorted(SRC_ROOT.rglob("*.py")):
        rel_str = py_file.relative_to(SRC_ROOT).as_posix()
        if rel_str in ALLOWED_UPDATE_CALLERS:
            continue

        tree = ast.parse(py_file.read_text(encoding="utf-8"), filename=str(py_file))
        for node in ast.walk(tree):
            if not isinstance(node, ast.Call):
                continue
            func = node.func
            is_target_call = (
                isinstance(func, ast.Attribute) and func.attr == "update_if_version"
            ) or (isinstance(func, ast.Name) and func.id == "update_if_version")
            if is_target_call:
                unauthorized_calls.append(
                    f"{rel_str}:{node.lineno} -> unauthorized call to 'update_if_version()' "
                    "(only 'tracking/engine.py' may call it)"
                )

    assert not unauthorized_calls, "ADR-001 single-writer violations found:\n" + "\n".join(
        unauthorized_calls
    )


def test_relative_import_in_package_initializer_is_caught(tmp_path: Path) -> None:
    """Regression: `from ..tracking import history` inside `orders/__init__.py` must fail."""
    orders_dir = tmp_path / "orders"
    orders_dir.mkdir()
    (orders_dir / "__init__.py").write_text("from ..tracking import history\n", encoding="utf-8")

    violations = find_boundary_violations(tmp_path)
    assert any(
        "orders/__init__.py:1" in v and "couriertrack.tracking.history" in v for v in violations
    )


def test_shared_dependencies_requires_function_scope_for_concrete_imports(tmp_path: Path) -> None:
    """Regression: module-level `if` blocks in `shared/dependencies.py` are rejected, while
    provider functions importing concrete repositories pass."""
    shared_dir = tmp_path / "shared"
    shared_dir.mkdir()
    (shared_dir / "dependencies.py").write_text(
        "from couriertrack.orders.ports import OrdersPort\n"
        "if True:\n"
        "    from couriertrack.orders.repository import OrdersRepository\n"
        "def get_orders_repo() -> OrdersPort:\n"
        "    from couriertrack.couriers.repository import CouriersRepository\n"
        "    return CouriersRepository  # type: ignore[return-value]\n",
        encoding="utf-8",
    )

    violations = find_boundary_violations(tmp_path)
    assert violations
    assert all("shared/dependencies.py:3" in v for v in violations)
    assert any("OrdersRepository" in v for v in violations)
    assert not any("CouriersRepository" in v for v in violations)
