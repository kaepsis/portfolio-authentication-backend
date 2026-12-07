from datetime import UTC, datetime

from sqlalchemy import delete

from app.db.database import Database
from app.db.objects.models import RevokedToken


class TokenService:
    def __init__(self, db: Database) -> None:
        self.db = db

    def revoke(self, jti: str, expires_at: datetime) -> None:
        with self.db.session() as session:
            session.merge(RevokedToken(jti=jti, expires_at=expires_at))

    def is_revoked(self, jti: str) -> bool:
        with self.db.session() as session:
            return session.get(RevokedToken, jti) is not None

    def purge_expired(self) -> None:
        now_utc_naive = datetime.now(UTC).replace(tzinfo=None)
        with self.db.session() as session:
            session.execute(delete(RevokedToken).where(RevokedToken.expires_at < now_utc_naive))
