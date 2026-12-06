from typing import Annotated
from fastapi import Depends, HTTPException, Request
from fastapi.security import OAuth2PasswordBearer
from app.auth.tokens import decode_access_token
from app.db.objects.models import User
from app.db.objects.roles import Role

oauth2_scheme = OAuth2PasswordBearer(tokenUrl="/auth/login")

def get_current_user(request: Request, token: Annotated[str, Depends(oauth2_scheme)]) -> User:
    unauthorized = HTTPException(401, "Invalid or expired token", headers={"WWW-Authenticate": "Bearer"})
    user_id = decode_access_token(token)
    if user_id is None:
        raise unauthorized
    user = request.app.state.user_service.get_user(user_id)
    if user is None:
        raise unauthorized
    return user

CurrentUser = Annotated[User, Depends(get_current_user)]

def requires_admin(user: CurrentUser) -> User:
    if user.role != Role.ADMIN.value:
        raise HTTPException(403, "Admin privileges required")
    return user

AdminUser = Annotated[User, Depends(requires_admin)]

def _ensure_self_or_admin(current: CurrentUser, user_id: int) -> User:
    if current.id != user_id and current.role != Role.ADMIN.value:
        raise HTTPException(403, "Forbidden")
    return current

SelfOrAdmin = Annotated[User, Depends(_ensure_self_or_admin)]