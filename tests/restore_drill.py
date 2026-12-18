"""Stream a quiet Compose database into a one-use, offline PostgreSQL instance."""

import argparse
import re
import shutil
import subprocess
import time

# These aggregates intentionally contain no customer, staff or tracking identifiers.
SUMMARY = """
SELECT version_num, (SELECT count(*) FROM orders), (SELECT count(*) FROM couriers),
       (SELECT count(*) FROM status_history),
       (SELECT count(*) FROM orders AS o
        WHERE o.status IS DISTINCT FROM (
            SELECT h.to_status FROM status_history AS h
            WHERE h.order_id = o.id ORDER BY h.id DESC LIMIT 1
        ))
FROM alembic_version
"""
RESTORE = """
export PGDATA=/tmp/restore PGHOST=/tmp
initdb -D "$PGDATA" --no-sync --auth-host=reject --auth-local=trust >/dev/null
pg_ctl -w -D "$PGDATA" -l /tmp/server.log -o "-c listen_addresses='' -k /tmp" start >/dev/null
trap 'pg_ctl -D "$PGDATA" -m fast -w stop >/dev/null' EXIT
pg_restore -U postgres -d postgres --exit-on-error --no-owner --no-acl
psql -X -qAt -v ON_ERROR_STOP=1 -U postgres -d postgres -c "$1"
"""


def check_summary(before: bytes, after: bytes) -> str:
    if not re.fullmatch(rb"[A-Za-z0-9_]+(?:\|\d+){4}", before.strip()):
        raise ValueError("Expected one schema revision and four totals")
    if before.strip() != after.strip():
        raise ValueError("Totals differ. Check for concurrent writes and rerun on a quiet copy.")
    revision, orders, couriers, events, mismatch = after.decode().strip().split("|")
    if mismatch != "0":
        raise ValueError("Order statuses disagree with their latest history")
    return f"revision={revision} orders={orders} couriers={couriers} events={events}"


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--project", required=True, help="Existing, quiet Compose project")
    args = parser.parse_args()
    if not re.fullmatch(r"[a-z0-9][a-z0-9_-]*", args.project):
        parser.error("Invalid Compose project name")
    docker = shutil.which("docker")
    if not docker:
        parser.error("Docker CLI required")
    start = time.monotonic()
    source = [docker, "compose", "-p", args.project, "exec", "-T", "db", "sh", "-ec"]
    db = ' -U "$POSTGRES_USER" -d "$POSTGRES_DB"'
    before = subprocess.check_output(  # noqa: S603
        [*source, "exec psql -X -qAt -v ON_ERROR_STOP=1" + db + ' -c "$1"', "summary", SUMMARY],
        timeout=60,
    )
    destination = [
        docker,
        "run",
        "--rm",
        "-i",
        "--network=none",
        "--read-only",
        "--user=postgres",
        "--tmpfs=/tmp:rw,nosuid,nodev,size=512m,mode=1777",
        "--tmpfs=/var/lib/postgresql/data:rw,nosuid,nodev,size=1m",
        "--entrypoint=sh",
        "postgres:16-alpine",
        "-ec",
        RESTORE,
        "restore",
        SUMMARY,
    ]
    # Use a binary pipe, including on Windows. The archive never enters a shell text pipeline.
    with subprocess.Popen(  # noqa: S603
        [*source, "exec pg_dump -Fc --no-owner --no-acl" + db], stdout=subprocess.PIPE
    ) as dump:
        assert dump.stdout is not None
        try:
            after = subprocess.check_output(destination, stdin=dump.stdout, timeout=300)  # noqa: S603
        finally:
            dump.stdout.close()
            if dump.poll() is None:
                try:
                    dump.wait(timeout=5)
                except subprocess.TimeoutExpired:
                    dump.kill()
        if dump.wait() != 0:
            raise RuntimeError("Source dump failed")
    print(f"Restore verified in {time.monotonic() - start:.1f}s. {check_summary(before, after)}")


if __name__ == "__main__":
    main()
