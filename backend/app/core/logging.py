import logging
import re

_PAN_REGEX = re.compile(r"\b[A-Z]{5}[0-9]{4}[A-Z]\b")
_BEARER_REGEX = re.compile(r"Bearer\s+[A-Za-z0-9\-._~+/]+=*", re.IGNORECASE)
_DEMAT_REGEX = re.compile(r"\b\d{16}\b")


class PIIRedactingFilter(logging.Filter):
    """Redacts PAN numbers, Bearer tokens, and 16-digit Demat IDs from log messages."""

    def filter(self, record: logging.LogRecord) -> bool:
        msg = record.getMessage()
        msg = _PAN_REGEX.sub("[REDACTED_PAN]", msg)
        msg = _BEARER_REGEX.sub("Bearer [REDACTED_TOKEN]", msg)
        msg = _DEMAT_REGEX.sub("[REDACTED_DEMAT]", msg)
        record.msg = msg
        record.args = ()
        return True


def configure_logging() -> None:
    root = logging.getLogger()
    if not root.handlers:
        logging.basicConfig(
            level=logging.INFO,
            format="%(asctime)s | %(levelname)s | %(name)s | %(message)s",
        )
    redactor = PIIRedactingFilter()
    for handler in root.handlers:
        handler.addFilter(redactor)
