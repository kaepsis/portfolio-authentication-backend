import os
import uuid
from datetime import UTC, datetime, timedelta

import jwt

JWT_SECRET = os.environ["JWT_SECRET"]
ALG: str = "HS256"
ACCESS_TOKEN_MINUTES: int = 30


def create_access_token(user_id: int, token_version: int) -> str:
    now = datetime.now(UTC)
    payload: dict[str, str | datetime | int] = {
        "sub": str(user_id),
        "jti": uuid.uuid4().hex,
        "iat": now,
        "exp": now + timedelta(minutes=ACCESS_TOKEN_MINUTES),
        "tv": token_version,
    }
    return jwt.encode(payload, key=JWT_SECRET, algorithm=ALG)


def decode_access_token(token: str) -> dict | None:
    try:
        return jwt.decode(
            token,
            key=JWT_SECRET,
            algorithms=[ALG],
            options={"require": ["sub", "jti", "exp", "tv"]},
        )
    except jwt.InvalidTokenError:
        return None
