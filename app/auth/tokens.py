import os
from datetime import datetime, timedelta
import jwt

JWT_SECRET = os.environ["JWT_SECRET"]
ALG: str = "HS256"
ACCESS_TOKEN_MINUTES: int = 30

def create_access_token(user_id: int) -> str:
    now = datetime.now()
    payload: dict[str, str | datetime] = { "sub": str(user_id), "iat": now, "exp": now + timedelta(minutes=ACCESS_TOKEN_MINUTES) }
    return jwt.encode(payload, key=JWT_SECRET, algorithm=ALG)

def decode_access_token(token: str) -> int | None:
    try:
        payload = jwt.decode(token, key=JWT_SECRET, algorithms=[ALG])
        return int(payload["sub"])
    except (jwt.InvalidTokenError, KeyError, ValueError):
        return None