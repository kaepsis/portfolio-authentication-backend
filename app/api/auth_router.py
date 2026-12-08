from datetime import UTC, datetime
from typing import Annotated

from fastapi import APIRouter, Depends, Request
from fastapi.security import OAuth2PasswordRequestForm
from pydantic import BaseModel

from app.api.dependencies import CurrentUser, TokenClaims
from app.auth.tokens import create_access_token, decode_verification_token
from app.db.objects.models import User
from app.services.login_attempt_service import LOGIN_WINDOW
from app.services.user_service import UserService
from app.utils.constants import WWW_HEADERS, build_http_exception
from app.utils.errors import (
    EMAIL_NOT_VERIFIED,
    INCORRECT_MAIL_OR_PASSWORD,
    INVALID_VERIFICATION_LINK,
    TOO_MANY_LOGIN_ATTEMPTS,
)

router = APIRouter(prefix="/auth", tags=["auth"])


class Token(BaseModel):
    access_token: str
    token_type: str = "bearer"


@router.post("/login", response_model=Token)
def login(form: Annotated[OAuth2PasswordRequestForm, Depends()], request: Request) -> Token:
    request.app.state.login_attempt_service.purge_old()
    base_email = form.username.strip().lower()
    ip: str = request.client.host if request.client else "unknown"
    if request.app.state.login_attempt_service.is_blocked(base_email, ip):
        raise build_http_exception(
            429, TOO_MANY_LOGIN_ATTEMPTS, {"Retry-After": str(int(LOGIN_WINDOW.total_seconds()))}
        )
    user: User | None = request.app.state.user_service.authenticate(form.username, form.password)
    if user is None:
        request.app.state.login_attempt_service.record_failure(base_email, ip)
        raise build_http_exception(401, INCORRECT_MAIL_OR_PASSWORD, WWW_HEADERS)
    if not user.is_verified:
        raise build_http_exception(403, EMAIL_NOT_VERIFIED)
    request.app.state.token_service.purge_expired()
    request.app.state.login_attempt_service.clear(base_email, ip)
    return Token(access_token=create_access_token(user.id, user.token_version))


@router.post("/logout", status_code=204)
def logout(claims: TokenClaims, request: Request) -> None:
    expires_at: datetime = datetime.fromtimestamp(claims["exp"], UTC).replace(tzinfo=None)
    request.app.state.token_service.revoke(claims["jti"], expires_at)


@router.post("/logout-all", status_code=204)
def logout_all(user: CurrentUser, request: Request) -> None:
    request.app.state.user_service.revoke_all_tokens(user.id)


@router.get("/verify-email", response_model=dict[str, str], status_code=200)
def verify_email(token: str, request: Request) -> dict[str, str]:
    claims: dict | None = decode_verification_token(token)
    if claims is None:
        raise build_http_exception(400, INVALID_VERIFICATION_LINK)
    service: UserService = request.app.state.user_service
    if not service.mark_verified(int(claims["sub"])):
        raise build_http_exception(400, INVALID_VERIFICATION_LINK)
    return {"detail": "Email verificata"}
