from datetime import UTC, datetime, timedelta

import jwt

from app.auth.tokens import (
    ALG,
    JWT_SECRET,
    create_access_token,
    create_verification_token,
    decode_verification_token,
)
from tests.conftest import PASSWORD, login, outbox, register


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


def test_register_sends_verification_email(client):
    uid = register(client, "a@example.com", verify=False)
    to, token = outbox(client).sent[-1]
    assert to == "a@example.com"
    claims = decode_verification_token(token)
    assert claims is not None
    assert claims["sub"] == str(uid)


def test_login_unverified_returns_403(client):
    register(client, "a@example.com", verify=False)
    r = client.post("/auth/login", data={"username": "a@example.com", "password": PASSWORD})
    assert r.status_code == 403


def test_verify_email_then_login(client):
    register(client, "a@example.com", verify=False)
    token = outbox(client).last_token_for("a@example.com")
    assert client.get("/auth/verify-email", params={"token": token}).status_code == 200
    login(client, "a@example.com")


def test_verify_email_invalid_token_returns_400(client):
    assert client.get("/auth/verify-email", params={"token": "abc"}).status_code == 400


def test_verify_email_expired_token_returns_400(client):
    uid = register(client, "a@example.com", verify=False)
    expired = jwt.encode(
        {"sub": str(uid), "exp": datetime.now(UTC) - timedelta(hours=1), "typ": "verify"},
        JWT_SECRET,
        ALG,
    )
    assert client.get("/auth/verify-email", params={"token": expired}).status_code == 400


def test_access_token_cannot_verify_email(client):
    uid = register(client, "a@example.com", verify=False)
    access = create_access_token(uid, 0)
    assert client.get("/auth/verify-email", params={"token": access}).status_code == 400


def test_verification_token_cannot_authenticate(client, user):
    uid, _ = user
    headers = {"Authorization": f"Bearer {create_verification_token(uid)}"}
    assert client.get("/users/me", headers=headers).status_code == 401


def test_verify_email_unknown_user_returns_400(client):
    token = create_verification_token(9999)
    assert client.get("/auth/verify-email", params={"token": token}).status_code == 400
