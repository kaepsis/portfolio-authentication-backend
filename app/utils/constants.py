from fastapi import HTTPException

from app.utils.errors import INVALID_TOKEN

WWW_HEADERS: dict[str, str] = {"WWW-Authenticate": "Bearer"}


def build_http_exception(
    status_code: int, detail: str, headers: dict[str, str] | None = None
) -> HTTPException:
    return HTTPException(status_code, detail, headers)


UNAUTHORIZED = build_http_exception(401, INVALID_TOKEN, WWW_HEADERS)
