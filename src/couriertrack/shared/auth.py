"""First-party session cookies. Never trust a caller-supplied actor in secured mode."""

import secrets
from datetime import UTC, datetime, timedelta
from typing import Literal
from uuid import UUID

from fastapi import APIRouter, Depends, Request, Response
from pydantic import BaseModel, ConfigDict, Field, SecretStr, model_validator
from sqlalchemy import delete, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from couriertrack.shared.config import settings
from couriertrack.shared.db import get_db
from couriertrack.shared.errors import AppError
from couriertrack.shared.identity import (
    LoginSession,
    Staff,
    digest,
    password_hash,
    revoke_all,
    throttle,
    verify_password,
)
from couriertrack.shared.logging import get_logger
from couriertrack.shared.remote import ROLE, call, internal

router = APIRouter(prefix="/auth", tags=["staff"])
logger = get_logger("couriertrack.identity")
COOKIE = "ct_session"
LIFETIME = 8 * 3600


class Credentials(BaseModel):
    login: str = Field(min_length=3, max_length=64, pattern=r"^[a-zA-Z0-9_.-]+$")
    password: SecretStr = Field(min_length=1, max_length=256)


class NewAccount(Credentials):
    password: SecretStr = Field(min_length=12, max_length=256)
    role: Literal["admin", "dispatcher", "courier"]
    courier_id: UUID | None = None

    @model_validator(mode="after")
    def check_courier(self) -> "NewAccount":
        if (self.role == "courier") != (self.courier_id is not None):
            raise ValueError("Only courier logins require a courier ID.")
        return self


class Profile(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: UUID
    login: str
    role: str
    active: bool
    courier_id: UUID | None


class AccountState(BaseModel):
    active: bool


def require_header(request: Request) -> None:
    # Cross-origin forms cannot set this custom header. Do not enable credentialed
    # cross-origin requests. The gateway and client use the same origin.
    if request.method not in {"GET", "HEAD"} and request.headers.get("X-CT-Request") != "1":
        raise AppError("CSRF_REJECTED", "Missing same-origin request header.", 403)


def current_staff(request: Request, db: Session = Depends(get_db)) -> Staff:
    if ROLE not in {"combined", "identity"}:
        require_header(request)
        profile = Profile.model_validate(
            call("identity", "/auth/me", cookie=request.headers.get("cookie", ""))
        )
        request.state.actor = f"{profile.role}:{profile.id}"
        return Staff(**profile.model_dump())
    token = request.cookies.get(COOKIE)
    account = None
    if token:
        account = db.scalar(
            select(Staff)
            .join(LoginSession, LoginSession.staff_id == Staff.id)
            .where(
                LoginSession.digest == digest(token),
                LoginSession.expires > datetime.now(UTC),
                Staff.active.is_(True),
            )
        )
    if account is None:
        raise AppError("SIGN_IN_REQUIRED", "Please sign in.", 401)
    require_header(request)
    request.state.actor = f"{account.role}:{account.id}"
    return account


def require_dispatcher(request: Request, db: Session = Depends(get_db)) -> None:
    if settings.auth_required:
        account = current_staff(request, db)
        if account.role not in {"admin", "dispatcher"}:
            raise AppError("FORBIDDEN", "Dispatcher access required.", 403)


def admin(account: Staff = Depends(current_staff)) -> Staff:
    if account.role != "admin":
        raise AppError("FORBIDDEN", "Administrator access required.", 403)
    return account


@router.get("/me")
def me(request: Request, db: Session = Depends(get_db)) -> Profile | None:
    if not settings.auth_required and not request.cookies.get(COOKIE):
        return None
    return Profile.model_validate(current_staff(request, db))


@router.post("/login", response_model=Profile)
def login(
    body: Credentials, request: Request, response: Response, db: Session = Depends(get_db)
) -> Staff:
    require_header(request)
    username = body.login.lower()
    throttle(db, request.client.host if request.client else "local", 60, source=True)
    throttle(db, username, 10)
    db.commit()
    account = db.scalar(select(Staff).where(Staff.login == username).with_for_update())
    if not verify_password(account, body.password.get_secret_value()) or account is None:
        logger.warning("staff_login_denied")
        raise AppError("BAD_CREDENTIALS", "Incorrect login or password.", 401)
    token = secrets.token_urlsafe(32)
    now = datetime.now(UTC)
    previous = request.cookies.get(COOKIE)
    if previous:
        db.execute(delete(LoginSession).where(LoginSession.digest == digest(previous)))
    db.execute(delete(LoginSession).where(LoginSession.expires <= now))
    db.add(
        LoginSession(
            digest=digest(token), staff_id=account.id, expires=now + timedelta(seconds=LIFETIME)
        )
    )
    db.commit()
    response.set_cookie(
        COOKIE,
        token,
        max_age=LIFETIME,
        httponly=True,
        secure=settings.secure_cookie,
        samesite="strict",
    )
    logger.info("staff_login", staff_id=str(account.id))
    return account


@router.post("/logout")
def logout(request: Request, response: Response, db: Session = Depends(get_db)) -> dict[str, bool]:
    require_header(request)
    db.execute(
        delete(LoginSession).where(LoginSession.digest == digest(request.cookies.get(COOKIE, "")))
    )
    db.commit()
    response.delete_cookie(COOKIE, httponly=True, secure=settings.secure_cookie, samesite="strict")
    return {"signed_out": True}


def create_account(db: Session, body: NewAccount) -> Staff:
    if (
        ROLE == "identity"
        and body.courier_id
        and not call("delivery", "/internal/v1/active", [str(body.courier_id)])
    ):
        raise AppError("COURIER_INACTIVE", "Choose an active courier.", 409)
    account = Staff(
        login=body.login.lower(),
        password_hash=password_hash(body.password.get_secret_value()),
        role=body.role,
        courier_id=body.courier_id,
    )
    db.add(account)
    try:
        db.commit()
    except IntegrityError as exc:
        db.rollback()
        raise AppError("ACCOUNT_CONFLICT", "Login or courier link is unavailable.", 409) from exc
    return account


if ROLE == "identity":

    @router.post("/internal/sessions", dependencies=[Depends(internal)])
    def sessions(tokens: list[str], db: Session = Depends(get_db)) -> list[str]:
        return list(
            db.scalars(
                select(LoginSession.digest)
                .join(Staff, Staff.id == LoginSession.staff_id)
                .where(
                    LoginSession.digest.in_(tokens),
                    LoginSession.expires > datetime.now(UTC),
                    Staff.active,
                )
            )
        )


@router.get("/users", response_model=list[Profile])
def list_staff(_: Staff = Depends(admin), db: Session = Depends(get_db)) -> list[Staff]:
    return list(db.scalars(select(Staff).order_by(Staff.login)))


@router.post("/users", response_model=Profile, status_code=201)
def add_staff(
    body: NewAccount, actor: Staff = Depends(admin), db: Session = Depends(get_db)
) -> Staff:
    account = create_account(db, body)
    logger.info("staff_created", administrator=str(actor.id), staff_id=str(account.id))
    return account


@router.patch("/users/{staff_id}", response_model=Profile)
def set_active(
    staff_id: UUID,
    body: AccountState,
    actor: Staff = Depends(admin),
    db: Session = Depends(get_db),
) -> Staff:
    if staff_id == actor.id:
        raise AppError("SELF_CHANGE", "Cannot change your own access.", 409)
    account = db.get(Staff, staff_id, with_for_update=True)
    if account is None:
        raise AppError("STAFF_NOT_FOUND", "Account not found.", 404)
    account.active = body.active
    revoke_all(db, staff_id)
    db.commit()
    logger.info("staff_access_changed", administrator=str(actor.id), staff_id=str(staff_id))
    return account
