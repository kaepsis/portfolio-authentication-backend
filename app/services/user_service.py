from app.db.database import Database
from app.db.objects.models import User
import hashlib

class UserService:

    pass

    def __init__(self, db: Database) -> None:
        self.db = db

    def get_user(self, email: str) -> User | None:
        with self.db.session() as session:
            return session.get(User, email)

    def create_user(self, email: str, password: str) -> User:
        with self.db.session() as session:
            hashed_password: str = hashlib.sha256(password)
            user = User(email=email, password=hashed_password)
            session.add(user)
            session.flush()
            session.refresh()
            return user

    def delete_user(self, user_id: int) -> bool:
        with self.db.session() as session:
            user = session.get(User, user_id)
            if user is None:
                return False
            session.delete(user)
            return True