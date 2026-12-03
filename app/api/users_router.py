from fastapi import APIRouter, HTTPException, Request
from pydantic import BaseModel, ConfigDict
from app.services.user_service import UserService
from app.db.objects.models import User
from typing import List, Dict

router = APIRouter(prefix="/users", tags=["users"])

class UserCreate(BaseModel):
    email: str
    password: str

class UserUpdate(BaseModel):
    password: str
    display_name: str

class UserResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    email: str
    password: str
    display_name: str

@router.post("", response_model=UserResponse, status_code=201)
def create_user(payload: UserCreate, request: Request) -> UserResponse:
    service: UserService = request.app.state.user_service
    created: User = service.create_user(payload.email, payload.password)
    return UserResponse.model_validate(created)

@router.delete("/{user_id}", status_code=204)
def delete_user(user_id: int, request: Request) -> None:
    service: UserService = request.app.state.user_service
    deleted: bool = service.delete_user(user_id)
    if not deleted:
        raise HTTPException(status_code=404, detail="User not found")

@router.get("", response_model=Dict[str, int | List[UserResponse]], status_code=200)
def get_users(request: Request) -> Dict[str, int | List[UserResponse]]:
    service: UserService = request.app.state.user_service
    users: List[User] = service.retrieve_all()
    user_count = len(users)
    return {"count": user_count, "users": [UserResponse.model_validate(user) for user in users]}

@router.get("/{user_id}", response_model=UserResponse, status_code=200)
def get_user(user_id: int, request: Request) -> UserResponse:
    service: UserService = request.app.state.user_service
    user: User | None = service.get_user(user_id)
    if not user:
        raise HTTPException(status_code=404, detail="User not found")
    return UserResponse.model_validate(user)

@router.patch("/{user_id}", response_model=UserResponse, status_code=200)
def update_user(user_id: int, payload: UserUpdate, request: Request) -> UserResponse:
    service: UserService = request.app.state.user_service
    user: User | None = service.get_user(user_id)
    if not user:
        raise HTTPException(status_code=404, detail="User not found")
    updated_user: User | None = service.update_user(user_id, payload.display_name, payload.password)
    if not updated_user:
        raise HTTPException(status_code=400, detail="Invalid payload")
    return UserResponse.model_validate(updated_user)