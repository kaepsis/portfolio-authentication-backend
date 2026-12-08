from datetime import UTC, datetime, timedelta

from sqlalchemy import delete, func, select

from app.db.database import Database
from app.db.objects.models import LoginAttempt

MAX_FAILED_LOGINS: int = 5
LOGIN_WINDOW: timedelta = timedelta(minutes=15)


class LoginAttemptService:
    def __init__(self, db: Database) -> None:
        self.db = db

    def is_blocked(self, email: str, ip: str) -> bool:
        now_utc_naive = datetime.now(UTC).replace(tzinfo=None)
        window_start = now_utc_naive - LOGIN_WINDOW
        with self.db.session() as session:
            stmt = (
                select(func.count())
                .select_from(LoginAttempt)
                .where(
                    LoginAttempt.ip == ip,
                    LoginAttempt.email == email,
                    LoginAttempt.attempted_at >= window_start,
                )
            )
            return (session.scalar(stmt) or 0) >= MAX_FAILED_LOGINS

    def record_failure(self, email: str, ip: str) -> None:
        now_utc_naive = datetime.now(UTC).replace(tzinfo=None)
        with self.db.session() as session:
            login_attempt = LoginAttempt(email=email, ip=ip, attempted_at=now_utc_naive)
            session.add(login_attempt)

    def clear(self, email: str, ip: str) -> None:
        with self.db.session() as session:
            session.execute(
                delete(LoginAttempt).where(LoginAttempt.ip == ip, LoginAttempt.email == email)
            )

    def purge_old(self) -> None:
        now_utc_naive = datetime.now(UTC).replace(tzinfo=None)
        window_start = now_utc_naive - LOGIN_WINDOW
        with self.db.session() as session:
            session.execute(delete(LoginAttempt).where(LoginAttempt.attempted_at < window_start))
