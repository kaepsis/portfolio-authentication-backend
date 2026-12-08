import os

os.environ.setdefault("JWT_SECRET", "dummy-secret-for-tests-only-0123456789")

import pytest
from fastapi.testclient import TestClient

from app.db.database import Database
from app.db.objects.models import Base, User
from app.db.objects.roles import Role
from main import PFAuthentication

PASSWORD: str = "testpass123"


@pytest.fixture
def db(tmp_path) -> Database:
    database = Database(f"sqlite:///{tmp_path}/test.db")
    Base.metadata.create_all(database.engine)
    return database


@pytest.fixture
def client(db) -> TestClient:
    return TestClient(PFAuthentication(db=db).api)


def register(client: TestClient, email: str) -> int:
    r = client.post("/users", json={"email": email, "password": PASSWORD})
    assert r.status_code == 201
    return r.json()["id"]


def login(client: TestClient, email: str, password: str = PASSWORD) -> dict[str, str]:
    r = client.post("/auth/login", data={"username": email, "password": password})
    assert r.status_code == 200
    return {"Authorization": f"Bearer {r.json()['access_token']}"}


@pytest.fixture
def user(client: TestClient) -> tuple[int, dict]:
    uid = register(client, "user@example.com")
    return uid, login(client, "user@example.com")


@pytest.fixture
def admin(client: TestClient, db: Database) -> tuple[int, dict]:
    uid = register(client, "admin@example.com")
    with db.session() as s:
        admin_user = s.get(User, uid)
        assert admin_user is not None
        admin_user.role = Role.ADMIN.value
    return uid, login(client, "admin@example.com")
