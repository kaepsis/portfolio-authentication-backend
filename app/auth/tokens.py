import os
import uuid
from datetime import UTC, datetime, timedelta

import jwt

JWT_SECRET = os.environ["JWT_SECRET"]
ALG: str = "HS256"
ACCESS_TOKEN_MINUTES: int = 30
VERIFICATION_TOKEN_HOURS: int = 24


def create_access_token(user_id: int, token_version: int) -> str:
    now = datetime.now(UTC)
    payload: dict[str, str | datetime | int] = {
        "sub": str(user_id),
        "jti": uuid.uuid4().hex,
        "iat": now,
        "exp": now + timedelta(minutes=ACCESS_TOKEN_MINUTES),
        "tv": token_version,
        "typ": "access",
    }
    return jwt.encode(payload, key=JWT_SECRET, algorithm=ALG)


def decode_access_token(token: str) -> dict | None:
    try:
        claims = jwt.decode(
            token,
            key=JWT_SECRET,
            algorithms=[ALG],
            options={"require": ["sub", "jti", "exp", "tv", "typ"]},
        )
        if claims["typ"] != "access":
            return None
        return claims
    except jwt.InvalidTokenError:
        return None


def create_verification_token(user_id: int) -> str:
    now = datetime.now(UTC)
    payload: dict[str, str | datetime | int] = {
        "sub": str(user_id),
        "iat": now,
        "exp": now + timedelta(hours=VERIFICATION_TOKEN_HOURS),
        "typ": "verify",
    }
    return jwt.encode(payload, key=JWT_SECRET, algorithm=ALG)


def decode_verification_token(token: str) -> dict | None:
    try:
        claims = jwt.decode(
            token,
            key=JWT_SECRET,
            algorithms=[ALG],
            options={"require": ["sub", "exp", "typ"]},
        )
        if claims["typ"] != "verify":
            return None
        return claims
    except jwt.InvalidTokenError:
        return None
