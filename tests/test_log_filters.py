import logging

from app.utils.log_filters import RedactQueryTokensFilter, redact_query


def access_record(path: str) -> logging.LogRecord:
    return logging.LogRecord(
        name="uvicorn.access",
        level=logging.INFO,
        pathname=__file__,
        lineno=1,
        msg='%s - "%s %s HTTP/%s" %d',
        args=("1.2.3.4:0", "GET", path, "1.1", 200),
        exc_info=None,
    )


def test_redact_query_hides_token_value() -> None:
    assert redact_query("/auth/verify-email?token=abc.def.ghi") == (
        "/auth/verify-email?token=[REDACTED]"
    )


def test_redact_query_keeps_other_params() -> None:
    assert redact_query("/x?page=2&token=secret&sort=asc") == (
        "/x?page=2&token=[REDACTED]&sort=asc"
    )


def test_redact_query_leaves_paths_without_token_untouched() -> None:
    assert redact_query("/users/me") == "/users/me"
    assert redact_query("/x?mytoken=keep") == "/x?mytoken=keep"


def test_filter_rewrites_access_log_line() -> None:
    record = access_record("/auth/verify-email?token=eyJhbGciOi.payload.sig")
    assert RedactQueryTokensFilter().filter(record) is True
    message = record.getMessage()
    assert "eyJhbGciOi" not in message
    assert "/auth/verify-email?token=[REDACTED]" in message


def test_filter_ignores_other_records() -> None:
    record = logging.LogRecord("x", logging.INFO, __file__, 1, "hello %s", ("w",), None)
    assert RedactQueryTokensFilter().filter(record) is True
    assert record.getMessage() == "hello w"
