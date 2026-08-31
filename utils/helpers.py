"""Small reusable helpers used across tests."""
import time
from typing import Callable, Type
from uuid import uuid4


def unique_email(prefix: str = "user") -> str:
    return f"{prefix}_{uuid4().hex[:10]}@example.com"


def unique_string(prefix: str = "val") -> str:
    return f"{prefix}_{uuid4().hex[:10]}"


def retry(
    fn: Callable,
    *,
    attempts: int = 3,
    delay_seconds: float = 0.5,
    exceptions: tuple[Type[BaseException], ...] = (AssertionError,),
):
    """
    Retry helper for genuinely flaky conditions only (e.g. eventual-consistency
    checks against the database right after a write). NOT meant to be used to
    paper over deterministic API bugs -- use sparingly and intentionally.
    """
    last_exc = None
    for attempt in range(1, attempts + 1):
        try:
            return fn()
        except exceptions as exc:  # noqa: PERF203
            last_exc = exc
            if attempt < attempts:
                time.sleep(delay_seconds)
    raise last_exc
