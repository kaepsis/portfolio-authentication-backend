from sqlalchemy import func, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.db.database import Database
from app.db.objects.models import User
from app.db.objects.roles import Role
from app.utils.password_utils import hash_password, verify_password


class EmailAlreadyExists(Exception):
    pass


class LastAdminError(Exception):
    pass


class UserService:
    def __init__(self, db: Database) -> None:
        self.db = db
        self._DUMMY_HASH = hash_password("dummy-hash")

    def authenticate(self, email: str, password: str) -> User | None:
        with self.db.session() as session:
            user = session.scalar(select(User).where(User.email == email))
        if user is None:
            verify_password(self._DUMMY_HASH, password)
            return None
        if not verify_password(user.password, password):
            return None
        return user

    def get_user(self, user_id: int) -> User | None:
        with self.db.session() as session:
            return session.get(User, user_id)

    def create_user(
        self, email: str, password: str, role: Role = Role.DEFAULT, is_verified: bool = False
    ) -> User:
        try:
            with self.db.session() as session:
                user = User(
                    email=email,
                    password=hash_password(password),
                    role=role.value,
                    is_verified=is_verified,
                )
                session.add(user)
                session.flush()
                session.refresh(user)
                return user
        except IntegrityError as e:
            raise EmailAlreadyExists(email) from e

    def delete_user(self, user_id: int) -> bool:
        with self.db.session() as session:
            user = session.get(User, user_id, with_for_update=True)
            if user is None:
                return False
            deleting_admin = user.role == Role.ADMIN.value
            if deleting_admin and self._count_admins(session) == 1:
                raise LastAdminError()
            session.delete(user)
            return True

    def retrieve_all(self) -> list[User]:
        with self.db.session() as session:
            statement = select(User)
            return list(session.scalars(statement).all())

    def _count_admins(self, session: Session) -> int:
        stmt = (
            select(func.count())
            .select_from(User)
            .where(User.role == Role.ADMIN.value)
            .with_for_update()
        )
        return session.scalar(stmt) or 0

    def change_user_displayname(self, user_id: int, display_name: str | None = None) -> User | None:
        with self.db.session() as session:
            user: User | None = session.get(User, user_id)
            if user is None:
                return None
            if display_name:
                user.display_name = display_name
            session.flush()
            return user

    def update_user_password(self, user_id: int, password: str) -> User | None:
        with self.db.session() as session:
            user: User | None = session.get(User, user_id)
            if user is None:
                return None
            user.password = hash_password(password)
            user.token_version += 1
            session.flush()
            return user

    def change_user_role(self, user_id: int, role: Role) -> User | None:
        with self.db.session() as session:
            user: User | None = session.get(User, user_id, with_for_update=True)
            if user is None:
                return None
            demoting_admin = user.role == Role.ADMIN.value and role != Role.ADMIN
            if demoting_admin and self._count_admins(session) == 1:
                raise LastAdminError()
            user.role = role.value
            session.flush()
            return user

    def revoke_all_tokens(self, user_id: int) -> None:
        with self.db.session() as session:
            user: User | None = session.get(User, user_id)
            if user is not None:
                user.token_version += 1

    def mark_verified(self, user_id: int) -> bool:
        with self.db.session() as session:
            user: User | None = session.get(User, user_id)
            if user is None:
                return False
            user.is_verified = True
            return True
