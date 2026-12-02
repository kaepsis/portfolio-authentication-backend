from fastapi import APIRouter, HTTPException, Request
from pydantic import BaseModel, ConfigDict
from app.services.user_service import UserService
from app.db.objects.models import User

router = APIRouter(prefix="/users", tags=["users"])

class UserCreate(BaseModel):
    email: str
    password: str

class UserRespose(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    email: str
    password: str

@router.post("", response_model=UserRespose, status_code=201)
def create_user(payload: UserCreate, request: Request) -> UserRespose:
    service: UserService = request.app.state.user_service
    created: User = service.create_user(payload.email, payload.password)
    return UserRespose.model_validate(created)

@router.delete("/{user_id}", status_code=204)
def delete_user(user_id: int, request: Request) -> None:
    service = UserService = request.app.state.user_service
    deleted: User = service.delete_user(user_id)
    if not deleted:
        raise HTTPException(status_code=404, detail="User not found")
