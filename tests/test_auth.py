from datetime import UTC, datetime, timedelta

import jwt

from app.auth.tokens import ALG, JWT_SECRET
from tests.conftest import PASSWORD, login, register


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


def failed_login(client, email: str) -> None:
    r = client.post("/auth/login", data={"username": email, "password": "sbagliata1"})
    assert r.status_code == 401


def test_login_blocked_after_5_failures(client):
    register(client, "a@example.com")
    for _ in range(5):
        failed_login(client, "a@example.com")
    # anche con la password giusta il 6° tentativo è bloccato
    r = client.post("/auth/login", data={"username": "a@example.com", "password": PASSWORD})
    assert r.status_code == 429
    assert r.headers["Retry-After"] == "900"


def test_successful_login_resets_counter(client):
    register(client, "a@example.com")
    for _ in range(4):
        failed_login(client, "a@example.com")
    login(client, "a@example.com")
    # senza l'azzeramento sarebbero 8 fallimenti e il login darebbe 429
    for _ in range(4):
        failed_login(client, "a@example.com")
    login(client, "a@example.com")
