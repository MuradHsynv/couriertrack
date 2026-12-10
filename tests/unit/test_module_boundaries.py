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


def _resolve_module_path(file_path: Path) -> str:
    rel = file_path.relative_to(SRC_ROOT)
    parts = list(rel.with_suffix("").parts)
    if parts[-1] == "__init__":
        parts = parts[:-1]
    return ".".join(["couriertrack", *parts])


def _resolve_relative_import(current_module: str, node: ast.ImportFrom) -> str:
    package_parts = current_module.split(".")[:-1]
    up = node.level - 1
    if up > len(package_parts):
        return ""
    base = package_parts[: len(package_parts) - up]
    if node.module:
        base.extend(node.module.split("."))
    return ".".join(base)


def _iter_imported_targets(file_path: Path, current_module: str) -> list[tuple[int, str, bool]]:
    """Return `(lineno, target_module, is_top_level)` for every import in `file_path`."""
    tree = ast.parse(file_path.read_text(encoding="utf-8"), filename=str(file_path))
    top_level_nodes = set(tree.body)
    results: list[tuple[int, str, bool]] = []

    for node in ast.walk(tree):
        is_top = node in top_level_nodes
        if isinstance(node, ast.Import):
            for alias in node.names:
                results.append((node.lineno, alias.name, is_top))
        elif isinstance(node, ast.ImportFrom):
            target = (
                _resolve_relative_import(current_module, node)
                if node.level > 0
                else (node.module or "")
            )
            if target:
                results.append((node.lineno, target, is_top))
                for alias in node.names:
                    results.append((node.lineno, f"{target}.{alias.name}", is_top))

    return results


def _check_violation(
    owner: str,
    rel_file: str,
    lineno: int,
    target: str,
    is_top_level: bool,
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
            if rel_file == "shared/dependencies.py" and (is_port or not is_top_level):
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


def test_module_boundaries_are_respected() -> None:
    violations: list[str] = []

    for py_file in sorted(SRC_ROOT.rglob("*.py")):
        rel = py_file.relative_to(SRC_ROOT)
        rel_str = rel.as_posix()
        owner = "main" if len(rel.parts) == 1 else rel.parts[0]
        current_module = _resolve_module_path(py_file)

        for lineno, target, is_top_level in _iter_imported_targets(py_file, current_module):
            violation = _check_violation(owner, rel_str, lineno, target, is_top_level)
            if violation is not None:
                violations.append(violation)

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
