from fastapi import APIRouter, HTTPException, Request
from pydantic import BaseModel, ConfigDict, EmailStr, Field
from app.services.user_service import UserService, EmailAlreadyExists, LastAdminError
from app.db.objects.models import User
from app.db.objects.roles import Role
from app.api.dependencies import AdminUser, CurrentUser, SelfOrAdmin
from typing import List, Dict

router = APIRouter(prefix="/users", tags=["users"])

class UserCreate(BaseModel):
    email: EmailStr
    password: str = Field(min_length=8, max_length=128)

class UserUpdate(BaseModel):
    password: str | None = Field(min_length=8, max_length=128, default=None)
    display_name: str | None = Field(None, max_length=32)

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
        raise HTTPException(status_code=404, detail="User not found")
    return user

@router.post("", response_model=UserResponse, status_code=201)
def create_user(payload: UserCreate, request: Request) -> UserResponse:
    service: UserService = request.app.state.user_service
    try:
        created: User = service.create_user(payload.email, payload.password)
    except EmailAlreadyExists:
        raise HTTPException(status_code=409, detail="Email already registered")
    return UserResponse.model_validate(created)

@router.delete("/{user_id}", status_code=204)
def delete_user(user_id: int, request: Request, admin: AdminUser) -> None:
    service: UserService = request.app.state.user_service
    try:
        deleted: bool = service.delete_user(user_id)
    except LastAdminError:
        raise HTTPException(status_code=409, detail="Cannot remove the last admin")
    if not deleted:
        raise HTTPException(status_code=404, detail="User not found")

@router.get("", response_model=Dict[str, int | List[UserResponse]], status_code=200)
def get_users(request: Request, admin: AdminUser) -> Dict[str, int | List[UserResponse]]:
    service: UserService = request.app.state.user_service
    users: List[User] = service.retrieve_all()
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
def update_user(user_id: int, payload: UserUpdate, request: Request, self_or_admin: SelfOrAdmin) -> UserResponse:
    service: UserService = request.app.state.user_service
    updated_user: User | None = service.update_user(user_id, payload.display_name, payload.password)
    if not updated_user:
        raise HTTPException(status_code=404, detail="User not found")
    return UserResponse.model_validate(updated_user)

@router.patch("/{user_id}/role", response_model=UserResponse, status_code=200)
def change_user_role(user_id: int, payload: UserRoleUpdate, request: Request, admin: AdminUser) -> UserResponse:
    service: UserService = request.app.state.user_service
    try:
        updated_user: User | None = service.change_user_role(user_id, role=payload.role)
    except LastAdminError:
        raise HTTPException(status_code=409, detail="Cannot remove the last admin")
    if not updated_user:
        raise HTTPException(status_code=404, detail="User not found")
    return UserResponse.model_validate(updated_user)