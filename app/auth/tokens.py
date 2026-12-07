import os
import uuid
from datetime import UTC, datetime, timedelta

import jwt

JWT_SECRET = os.environ["JWT_SECRET"]
ALG: str = "HS256"
ACCESS_TOKEN_MINUTES: int = 30


def create_access_token(user_id: int) -> str:
    now = datetime.now(UTC)
    payload: dict[str, str | datetime] = {
        "sub": str(user_id),
        "jti": uuid.uuid4().hex,
        "iat": now,
        "exp": now + timedelta(minutes=ACCESS_TOKEN_MINUTES),
    }
    return jwt.encode(payload, key=JWT_SECRET, algorithm=ALG)


def decode_access_token(token: str) -> dict | None:
    try:
        return jwt.decode(
            token, key=JWT_SECRET, algorithms=[ALG], options={"require": ["sub", "jti", "exp"]}
        )
    except jwt.InvalidTokenError:
        return None
