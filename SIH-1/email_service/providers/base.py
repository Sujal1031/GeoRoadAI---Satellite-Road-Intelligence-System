"""
Abstract Base Class for all Email Provider Adapters in Python.
"""

from abc import ABC, abstractmethod
from ..types import NormalizedEmailMessage, SendEmailResult


class BaseEmailProvider(ABC):
    @property
    @abstractmethod
    def name(self) -> str:
        """Identifier name of the provider adapter (e.g. 'smtp', 'mock', 'resend')."""
        pass

    @abstractmethod
    def send(self, message: NormalizedEmailMessage) -> SendEmailResult:
        """Dispatches pre-validated email message to the target delivery channel."""
        pass

    def verify_connection(self) -> bool:
        """Optional health check hook to verify connection/credentials."""
        return True
