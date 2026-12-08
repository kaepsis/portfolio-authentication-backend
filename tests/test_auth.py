from datetime import UTC, datetime, timedelta

import jwt

from app.auth.tokens import ALG, JWT_SECRET
from tests.conftest import login, register


def test_login_wrong_password_returns_401(client):
    register(client, "a@example.com")
    r = client.post("/auth/login", data={"username": "a@example.com", "password": "sbagliata1"})
    assert r.status_code == 401


def test_invalid_token_returns_401(client):
    headers = {"Authorization": "Bearer abc"}
    assert client.get("/users/me", headers=headers).status_code == 401


def test_invalid_fake_token_returns_401(client, user):
    uid, _ = user
    fake = jwt.encode(
        {"sub": str(uid), "jti": "x", "exp": 9999999999, "tv": 0},
        "chiave-sbagliata_chiave-sbagliata",
        algorithm="HS256",
    )
    headers = {"Authorization": f"Bearer {fake}"}
    assert client.get("/users/me", headers=headers).status_code == 401


def test_logout_revokes_token(client, user):
    _, headers = user
    assert client.get("/users/me", headers=headers).status_code == 200
    assert client.post("/auth/logout", headers=headers).status_code == 204
    assert client.get("/users/me", headers=headers).status_code == 401


def test_logout_all(client, user):
    _, phone = user
    pc = login(client, "user@example.com")
    assert client.get("/users/me", headers=phone).status_code == 200
    assert client.get("/users/me", headers=pc).status_code == 200
    assert client.post("/auth/logout-all", headers=phone).status_code == 204
    assert client.get("/users/me", headers=phone).status_code == 401
    assert client.get("/users/me", headers=pc).status_code == 401


def test_expired_token_returns_401(client, user):
    uid, _ = user
    expired_date = datetime.now(UTC) - timedelta(minutes=30)
    expired = jwt.encode(
        {"sub": str(uid), "jti": "x", "exp": expired_date, "tv": 0}, JWT_SECRET, ALG
    )
    headers = {"Authorization": f"Bearer {expired}"}
    assert client.get("/users/me", headers=headers).status_code == 401
