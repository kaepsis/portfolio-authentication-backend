from datetime import UTC, datetime
from typing import Annotated

from fastapi import APIRouter, Depends, Request
from fastapi.security import OAuth2PasswordRequestForm
from pydantic import BaseModel

from app.api.dependencies import CurrentUser, TokenClaims
from app.auth.tokens import create_access_token
from app.utils.constants import WWW_HEADERS, build_http_exception
from app.utils.errors import INCORRECT_MAIL_OR_PASSWORD

router = APIRouter(prefix="/auth", tags=["auth"])


class Token(BaseModel):
    access_token: str
    token_type: str = "bearer"


@router.post("/login", response_model=Token)
def login(form: Annotated[OAuth2PasswordRequestForm, Depends()], request: Request) -> Token:
    user = request.app.state.user_service.authenticate(form.username, form.password)
    if user is None:
        raise build_http_exception(401, INCORRECT_MAIL_OR_PASSWORD, WWW_HEADERS)
    request.app.state.token_service.purge_expired()
    return Token(access_token=create_access_token(user.id, user.token_version))


@router.post("/logout", status_code=204)
def logout(claims: TokenClaims, request: Request) -> None:
    expires_at: datetime = datetime.fromtimestamp(claims["exp"], UTC).replace(tzinfo=None)
    request.app.state.token_service.revoke(claims["jti"], expires_at)


@router.post("/logout-all", status_code=204)
def logout_all(user: CurrentUser, request: Request) -> None:
    request.app.state.user_service.revoke_all_tokens(user.id)
