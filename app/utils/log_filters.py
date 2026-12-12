import logging
import re

# Query parameters whose values must never reach the logs (e.g. the email verification link).
SENSITIVE_QUERY_PARAMS: tuple[str, ...] = ("token",)

_SENSITIVE_PARAM = re.compile(
    r"(?P<key>[?&](?:" + "|".join(SENSITIVE_QUERY_PARAMS) + r")=)[^&#\s]*",
    re.IGNORECASE,
)


def redact_query(path: str) -> str:
    return _SENSITIVE_PARAM.sub(r"\g<key>[REDACTED]", path)


class RedactQueryTokensFilter(logging.Filter):
    """Hides sensitive query parameters in uvicorn access log lines.

    uvicorn passes the request path as the third positional argument:
    (client_addr, method, full_path, http_version, status_code).
    """

    def filter(self, record: logging.LogRecord) -> bool:
        args = record.args
        if isinstance(args, tuple) and len(args) == 5 and isinstance(args[2], str):
            record.args = (*args[:2], redact_query(args[2]), *args[3:])
        return True


def install_access_log_redaction() -> None:
    logger = logging.getLogger("uvicorn.access")
    if not any(isinstance(f, RedactQueryTokensFilter) for f in logger.filters):
        logger.addFilter(RedactQueryTokensFilter())
