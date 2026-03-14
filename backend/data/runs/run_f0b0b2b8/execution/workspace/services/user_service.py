from typing import Optional

from schemas.user_schema import UserCreate, UserRead


_users: list[UserRead] = []


def get_users() -> list[UserRead]:
    return _users


def get_user(user_id: int) -> Optional[UserRead]:
    for user in _users:
        if user.id == user_id:
            return user
    return None


def create_user(user: UserCreate) -> UserRead:
    next_id = len(_users) + 1
    new_user = UserRead(id=next_id, name=user.name, email=user.email)
    _users.append(new_user)
    return new_user
