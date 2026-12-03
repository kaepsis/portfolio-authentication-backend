from app.db.database import Database
from app.db.objects.models import User
from typing import List, Optional
from sqlalchemy import select
from app.utils.password_utils import hash_password

class UserService:

    def __init__(self, db: Database) -> None:
        self.db = db

    def get_user(self, user_id: int) -> User | None:
        with self.db.session() as session:
            return session.get(User, user_id)

    def create_user(self, email: str, password: str) -> User:
        with self.db.session() as session:
            user = User(email=email, password=hash_password(password))
            session.add(user)
            session.flush()
            session.refresh(user)
            return user

    def delete_user(self, user_id: int) -> bool:
        with self.db.session() as session:
            user = session.get(User, user_id)
            if user is None:
                return False
            session.delete(user)
            return True

    def retrieve_all(self) -> List[User]:
        with self.db.session() as session:
            statement = select(User)
            return list(session.scalars(statement).all())

    def update_user(self, user_id: int, display_name: str, password: str) -> User | None:
        user: User | None = self.get_user(user_id)
        if not user:
            return None
        with self.db.session() as session:
            hashed_password = hash_password(password)
            user.password = hashed_password if user.password != hashed_password else user.password
            user.display_name = display_name if (user.display_name == "" or user.display_name != display_name) else user.display_name
            session.add(user)
            session.flush()
            session.refresh(user)
            return user