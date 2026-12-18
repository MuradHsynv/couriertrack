"""Staff identity, password verification and session storage."""

import hashlib
import secrets
from datetime import UTC, datetime, timedelta
from uuid import UUID, uuid4

from sqlalchemy import DateTime, case, delete
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.orm import Mapped, Session, mapped_column

from couriertrack.shared.db import Base
from couriertrack.shared.errors import AppError


class Staff(Base):
    __tablename__ = "staff"
    id: Mapped[UUID] = mapped_column(primary_key=True, default=uuid4)
    login: Mapped[str]
    password_hash: Mapped[str]
    role: Mapped[str]
    active: Mapped[bool] = mapped_column(default=True)
    courier_id: Mapped[UUID | None]


class LoginSession(Base):
    __tablename__ = "staff_sessions"
    digest: Mapped[str] = mapped_column(primary_key=True)
    staff_id: Mapped[UUID]
    expires: Mapped[datetime] = mapped_column(DateTime(timezone=True))


class LoginLimit(Base):
    __tablename__ = "login_limits"
    bucket: Mapped[int] = mapped_column(primary_key=True)
    attempts: Mapped[int]
    until: Mapped[datetime] = mapped_column(DateTime(timezone=True))


def digest(token: str) -> str:
    return hashlib.sha256(token.encode()).hexdigest()


def password_hash(password: str, salt: str | None = None) -> str:
    salt = salt or secrets.token_hex(16)
    result = hashlib.scrypt(
        password.encode(), salt=bytes.fromhex(salt), n=32768, r=8, p=3, maxmem=64 * 1024 * 1024
    )
    return f"scrypt-v1:{salt}:{result.hex()}"


def verify_password(account: Staff | None, password: str) -> bool:
    # Also perform the expensive derivation on an unknown username.
    saved = account.password_hash if account else f"scrypt-v1:{'0' * 32}:{'0' * 128}"
    candidate = password_hash(password, saved.split(":")[1])
    return secrets.compare_digest(saved, candidate) and account is not None and account.active


def throttle(db: Session, key: str, limit: int, *, source: bool = False) -> None:
    """Bound storage and serialize competing attempts in PostgreSQL across replicas."""
    now = datetime.now(UTC)
    until = now + timedelta(minutes=5)
    bucket = int(digest(key)[:5], 16) + (2**20 if source else 0)
    row = insert(LoginLimit).values(bucket=bucket, attempts=1, until=until)
    expired = LoginLimit.until <= now
    attempts = db.scalar(
        row.on_conflict_do_update(
            index_elements=[LoginLimit.bucket],
            set_={
                "attempts": case((expired, 1), else_=LoginLimit.attempts + 1),
                "until": case((expired, until), else_=LoginLimit.until),
            },
        ).returning(LoginLimit.attempts)
    )
    if attempts and attempts > limit:
        db.commit()
        raise AppError("LOGIN_LIMIT", "Too many sign-in attempts. Try again later.", 429)


def revoke_all(db: Session, account_id: UUID) -> None:
    db.execute(delete(LoginSession).where(LoginSession.staff_id == account_id))
