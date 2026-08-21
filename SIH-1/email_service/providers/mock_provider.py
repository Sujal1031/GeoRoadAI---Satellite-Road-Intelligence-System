"""
In-memory Mock Email Provider for testing and local terminal demonstrations.
"""

import time
import uuid
from typing import List, Optional
from .base import BaseEmailProvider
from ..types import EmailProviderError, NormalizedEmailMessage, SendEmailResult


class MockEmailProvider(BaseEmailProvider):
    def __init__(self):
        self.sent_messages: List[NormalizedEmailMessage] = []
        self._simulate_failure_count: int = 0
        self._simulate_failure_error: Optional[Exception] = None

    @property
    def name(self) -> str:
        return "mock"

    def clear(self) -> None:
        """Clears sent messages and failure flags."""
        self.sent_messages.clear()
        self._simulate_failure_count = 0
        self._simulate_failure_error = None

    def simulate_failures(self, count: int, error: Optional[Exception] = None) -> None:
        """Configures the mock to simulate transient or permanent errors on consecutive sends."""
        self._simulate_failure_count = count
        self._simulate_failure_error = error or EmailProviderError(
            message="Simulated temporary network outage (503 Service Unavailable)",
            provider=self.name,
            is_transient=True,
            status_code=503,
        )

    def send(self, message: NormalizedEmailMessage) -> SendEmailResult:
        if self._simulate_failure_count > 0:
            self._simulate_failure_count -= 1
            if self._simulate_failure_error:
                raise self._simulate_failure_error
            raise EmailProviderError(
                message="Simulated network connection drop",
                provider=self.name,
                is_transient=True,
            )

        self.sent_messages.append(message)
        total_recipients = len(message.to) + len(message.cc or []) + len(message.bcc or [])

        return SendEmailResult(
            success=True,
            message_id=f"mock-{int(time.time())}-{uuid.uuid4().hex[:8]}",
            provider=self.name,
            recipient_count=total_recipients,
            raw_response={"recorded": True},
        )

    def verify_connection(self) -> bool:
        return True
