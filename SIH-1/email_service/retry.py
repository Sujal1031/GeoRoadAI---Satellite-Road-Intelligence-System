"""
Exponential backoff and jitter retry policy for Python Email Service.
"""

import math
import random
import socket
import time
from typing import Any, Callable, Optional, TypeVar
from .types import EmailProviderError
from .logger import TerminalLogger

T = TypeVar("T")


def is_transient_error(error: Exception) -> bool:
    """Determines if an exception is transient (temporary network/rate limit glitch)."""
    if isinstance(error, EmailProviderError):
        return error.is_transient

    # Socket / Connection exceptions
    if isinstance(error, (socket.timeout, socket.gaierror, ConnectionResetError, ConnectionRefusedError, TimeoutError)):
        return True

    # SMTPServerDisconnected
    err_str = str(error).lower()
    if any(keyword in err_str for keyword in ["429", "500", "502", "503", "504", "timed out", "connection reset"]):
        return True

    return False


def calculate_backoff(attempt: int, base_delay_ms: int, max_delay_ms: int) -> float:
    """Calculates exponential backoff with full jitter in seconds."""
    calculated_ms = base_delay_ms * (2 ** attempt)
    capped_ms = min(calculated_ms, max_delay_ms)
    # Full jitter: random number between 0 and capped delay
    jittered_ms = random.uniform(0, capped_ms)
    return jittered_ms / 1000.0


def with_retry(
    operation: Callable[[], T],
    max_retries: int = 3,
    base_delay_ms: int = 1000,
    max_delay_ms: int = 10000,
    logger: Optional[TerminalLogger] = None,
    should_retry: Callable[[Exception], bool] = is_transient_error,
) -> T:
    """Executes a callable with automatic retries on transient failures."""
    last_error: Optional[Exception] = None

    for attempt in range(max_retries + 1):
        try:
            return operation()
        except Exception as error:
            last_error = error

            if attempt >= max_retries or not should_retry(error):
                if logger and attempt > 0:
                    logger.warn(
                        f"Retry aborted after {attempt} attempt(s).",
                        meta={"attempt": attempt, "max_retries": max_retries, "will_retry": False},
                    )
                raise error

            delay_sec = calculate_backoff(attempt, base_delay_ms, max_delay_ms)

            if logger:
                logger.warn(
                    f"Transient network glitch. Retrying in {delay_sec:.2f}s (Attempt {attempt + 1}/{max_retries})...",
                    meta={"attempt": attempt + 1, "delay_sec": round(delay_sec, 2), "error": str(error)},
                )

            time.sleep(delay_sec)

    if last_error:
        raise last_error
    raise RuntimeError("Unexpected retry loop termination.")
