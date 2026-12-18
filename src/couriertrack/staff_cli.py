"""Local operator setup and recovery. Passwords are never passed as arguments."""

import argparse
from getpass import getpass

from pydantic import SecretStr
from sqlalchemy import select, text

from couriertrack.shared.auth import NewAccount, create_account
from couriertrack.shared.db import SessionLocal
from couriertrack.shared.identity import Staff, password_hash, revoke_all
from couriertrack.shared.logging import get_logger


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("action", choices=["bootstrap", "reset"])
    parser.add_argument("login")
    args = parser.parse_args()
    password = getpass("New password (12–256 characters): ")
    if not 12 <= len(password) <= 256 or password != getpass("Repeat password: "):
        raise SystemExit("Invalid length or password mismatch.")
    with SessionLocal() as db:
        if args.action == "bootstrap":
            db.execute(text("LOCK TABLE staff IN EXCLUSIVE MODE"))
            if db.scalar(select(Staff.id).where(Staff.role == "admin").limit(1)):
                raise SystemExit("Administrator exists. Use the user management page.")
            account = create_account(
                db, NewAccount(login=args.login, password=SecretStr(password), role="admin")
            )
        else:
            account = db.scalar(
                select(Staff).where(Staff.login == args.login.lower()).with_for_update()
            )
            if not account:
                raise SystemExit("No such account.")
            account.password_hash = password_hash(password)
            revoke_all(db, account.id)
            db.commit()
        get_logger("staff_cli").info("operator_" + args.action, staff_id=str(account.id))


if __name__ == "__main__":
    main()
