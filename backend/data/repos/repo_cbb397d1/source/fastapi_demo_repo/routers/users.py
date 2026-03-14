from fastapi import APIRouter, HTTPException, status

from schemas.user_schema import UserCreate, UserRead
from services.user_service import create_user, get_user, get_users


router = APIRouter()


@router.get("", response_model=list[UserRead])
def list_users() -> list[UserRead]:
    return get_users()


@router.get("/{user_id}", response_model=UserRead)
def read_user(user_id: int) -> UserRead:
    user = get_user(user_id)
    if user is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="User not found",
        )
    return user


@router.post("", response_model=UserRead, status_code=status.HTTP_201_CREATED)
def add_user(user: UserCreate) -> UserRead:
    return create_user(user)
