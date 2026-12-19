"""Reusable decorators: plain, parameterised, and with functools.wraps."""

from __future__ import annotations

import functools
import logging
import time
from typing import Any, Callable, TypeVar

F = TypeVar("F", bound=Callable[..., Any])
logger = logging.getLogger(__name__)


def timed(func: F) -> F:
    """Log how long the wrapped function took."""

    @functools.wraps(func)
    def wrapper(*args: Any, **kwargs: Any) -> Any:
        start = time.perf_counter()
        try:
            return func(*args, **kwargs)
        finally:
            elapsed_ms = (time.perf_counter() - start) * 1000
            logger.debug("%s took %.2f ms", func.__qualname__, elapsed_ms)

    return wrapper  # type: ignore[return-value]


def log_calls(func: F) -> F:
    """Log every call with its arguments."""

    @functools.wraps(func)
    def wrapper(*args: Any, **kwargs: Any) -> Any:
        logger.info("-> %s args=%s kwargs=%s", func.__qualname__, args[1:] if args else args, kwargs)
        result = func(*args, **kwargs)
        logger.info("<- %s returned %r", func.__qualname__, result)
        return result

    return wrapper  # type: ignore[return-value]


def retry(times: int = 3, exceptions: tuple[type[BaseException], ...] = (Exception,), delay: float = 0.0):
    """Decorator *factory*: retry the wrapped function up to ``times`` times."""

    def decorator(func: F) -> F:
        @functools.wraps(func)
        def wrapper(*args: Any, **kwargs: Any) -> Any:
            for attempt in range(1, times + 1):
                try:
                    return func(*args, **kwargs)
                except exceptions as exc:
                    logger.warning("%s failed (attempt %d/%d): %s", func.__qualname__, attempt, times, exc)
                    if attempt == times:
                        raise
                    time.sleep(delay)

        return wrapper  # type: ignore[return-value]

    return decorator
