from fastapi import APIRouter, Request
from pydantic import BaseModel, ConfigDict, EmailStr, Field

from app.api.dependencies import AdminUser, CurrentUser
from app.auth.tokens import create_verification_token
from app.db.objects.models import User
from app.db.objects.roles import Role
from app.services.email_service import EmailService
from app.services.user_service import EmailAlreadyExists, LastAdminError, UserService
from app.utils.constants import build_http_exception
from app.utils.errors import (
    EMAIL_ALREADY_REGISTERED,
    INVALID_ACTION,
    INVALID_PASSWORD,
    LAST_ADMIN,
    ONLY_SELF_PASSWORD_CHANGE,
    USER_NOT_FOUND,
)
from app.utils.password_utils import verify_password

router = APIRouter(prefix="/users", tags=["users"])


class UserCreate(BaseModel):
    email: EmailStr
    password: str = Field(min_length=8, max_length=128)


class UserUpdateDisplayName(BaseModel):
    display_name: str | None = Field(None, max_length=32)


class UserUpdatePassword(BaseModel):
    current_password: str = Field(max_length=128)
    password: str = Field(min_length=8, max_length=128)


class UserRoleUpdate(BaseModel):
    role: Role


class UserResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    email: EmailStr
    display_name: str | None = Field(None, max_length=32)
    role: str


def _assert_user(request: Request, user_id: int) -> User:
    service: UserService = request.app.state.user_service
    user: User | None = service.get_user(user_id)
    if not user:
        raise build_http_exception(404, USER_NOT_FOUND)
    return user


@router.post("", response_model=UserResponse, status_code=201)
def create_user(payload: UserCreate, request: Request) -> UserResponse:
    service: UserService = request.app.state.user_service
    try:
        created: User = service.create_user(payload.email, payload.password)
    except EmailAlreadyExists as err:
        raise build_http_exception(409, EMAIL_ALREADY_REGISTERED) from err
    email_service: EmailService = request.app.state.email_service
    verify_token: str = create_verification_token(created.id)
    email_service.send_verification_email(created.email, verify_token)
    return UserResponse.model_validate(created)


@router.delete("/{user_id}", status_code=204)
def delete_user(user_id: int, request: Request, admin: AdminUser) -> None:
    service: UserService = request.app.state.user_service
    try:
        deleted: bool = service.delete_user(user_id)
    except LastAdminError as err:
        raise build_http_exception(409, LAST_ADMIN) from err
    if not deleted:
        raise build_http_exception(404, USER_NOT_FOUND)


@router.get("", response_model=dict[str, int | list[UserResponse]], status_code=200)
def get_users(request: Request, admin: AdminUser) -> dict[str, int | list[UserResponse]]:
    service: UserService = request.app.state.user_service
    users: list[User] = service.retrieve_all()
    user_count = len(users)
    return {"count": user_count, "users": [UserResponse.model_validate(user) for user in users]}


@router.get("/me", response_model=UserResponse, status_code=200)
def get_me(request: Request, current_user: CurrentUser) -> UserResponse:
    return UserResponse.model_validate(current_user)


@router.get("/{user_id}", response_model=UserResponse, status_code=200)
def get_user(user_id: int, request: Request, admin: AdminUser) -> UserResponse:
    user: User = _assert_user(request, user_id)
    return UserResponse.model_validate(user)


@router.patch("/{user_id}", response_model=UserResponse, status_code=200)
def update_user(
    user_id: int, payload: UserUpdateDisplayName, request: Request, current_user: CurrentUser
) -> UserResponse:
    service: UserService = request.app.state.user_service
    if current_user.id != user_id:
        raise build_http_exception(403, INVALID_ACTION)
    updated_user: User | None = service.change_user_displayname(user_id, payload.display_name)
    if not updated_user:
        raise build_http_exception(404, USER_NOT_FOUND)
    return UserResponse.model_validate(updated_user)


@router.patch("/{user_id}/password", response_model=UserResponse, status_code=200)
def change_user_password(
    user_id: int, payload: UserUpdatePassword, request: Request, current_user: CurrentUser
) -> UserResponse:
    service: UserService = request.app.state.user_service
    if current_user.id != user_id:
        raise build_http_exception(403, ONLY_SELF_PASSWORD_CHANGE)
    user: User = _assert_user(request, user_id)
    is_current_password_valid: bool = verify_password(user.password, payload.current_password)
    if not is_current_password_valid:
        raise build_http_exception(403, INVALID_PASSWORD)
    updated_user: User | None = service.update_user_password(user_id, payload.password)
    if not updated_user:
        raise build_http_exception(404, USER_NOT_FOUND)
    return UserResponse.model_validate(updated_user)


@router.patch("/{user_id}/role", response_model=UserResponse, status_code=200)
def change_user_role(
    user_id: int, payload: UserRoleUpdate, request: Request, admin: AdminUser
) -> UserResponse:
    service: UserService = request.app.state.user_service
    try:
        updated_user: User | None = service.change_user_role(user_id, role=payload.role)
    except LastAdminError as err:
        raise build_http_exception(409, LAST_ADMIN) from err
    if not updated_user:
        raise build_http_exception(404, USER_NOT_FOUND)
    return UserResponse.model_validate(updated_user)
