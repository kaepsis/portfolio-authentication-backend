import os
from sqlalchemy import create_engine
from sqlalchemy.orm import Session, sessionmaker
from contextlib import contextmanager
from collections.abc import Generator

from app.db.objects.models import Base

def build_mariadb_url() -> str:
    user: str = os.getenv("MARIADB_USER", "default_user")
    password: str = os.getenv("MARIADB_PASSWORD", "default_password")
    host: str = os.getenv("MARIADB_HOST", "localhost")
    port: str = os.getenv("MARIADB_PORT", "3306")
    database: str = os.getenv("MARIADB_DATABASE", "admin_dashboard")
    return f"mysql+pymysql://{user}:{password}@{host}:{port}/{database}?charset=utf8mb4"

class Database:

    def __init__(self, database_url: str | None = None) -> None:
        url = database_url or build_mariadb_url()
        self.engine = create_engine(
            url,
            pool_pre_ping=True,
            pool_recycle=1800
        )
        self._session_factory = sessionmaker(
            bind=self.engine,
            autoflush=False,
            autocommit=False
        )

    def create_tables(self) -> None:
        Base.metadata.create_all(bind=self.engine)

    @contextmanager
    def session(self) -> Generator[Session, None, None]:
        db = self._session_factory()
        try:
            yield db
            db.commit()
        except Exception:
            db.rollback()
            raise
        finally:
            db.close()