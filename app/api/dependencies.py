from typing import Annotated

from fastapi import Depends, Request
from fastapi.security import OAuth2PasswordBearer

from app.auth.tokens import decode_access_token
from app.db.objects.models import User
from app.db.objects.roles import Role
from app.utils.constants import UNAUTHORIZED, build_http_exception
from app.utils.errors import ADMIN_REQUIRED

oauth2_scheme = OAuth2PasswordBearer(tokenUrl="/auth/login")


def get_token_claims(request: Request, token: Annotated[str, Depends(oauth2_scheme)]) -> dict:
    claims = decode_access_token(token)
    if claims is None or request.app.state.token_service.is_revoked(claims["jti"]):
        raise UNAUTHORIZED
    return claims


TokenClaims = Annotated[dict, Depends(get_token_claims)]


def get_current_user(request: Request, claims: TokenClaims) -> User:
    try:
        user_id = int(claims["sub"])
    except ValueError as err:
        raise UNAUTHORIZED from err
    user: User = request.app.state.user_service.get_user(user_id)
    if user is None or claims["tv"] != user.token_version:
        raise UNAUTHORIZED
    return user


CurrentUser = Annotated[User, Depends(get_current_user)]


def requires_admin(user: CurrentUser) -> User:
    if user.role != Role.ADMIN.value:
        raise build_http_exception(403, ADMIN_REQUIRED)
    return user


AdminUser = Annotated[User, Depends(requires_admin)]
