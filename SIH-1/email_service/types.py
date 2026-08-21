"""
Core domain models and exceptions for the Modular Email Service in Python.
"""

from dataclasses import dataclass, field
from datetime import datetime
from typing import Any, Dict, List, Optional, Union


@dataclass
class EmailAddress:
    email: str
    name: Optional[str] = None

    def formatted(self) -> str:
        """Returns standard RFC format: 'Name <email>' or 'email'."""
        if self.name:
            return f'"{self.name}" <{self.email}>'
        return self.email


RecipientInput = Union[str, EmailAddress, List[Union[str, EmailAddress]]]


@dataclass
class Attachment:
    filename: str
    content: Optional[bytes] = None
    path: Optional[str] = None
    content_type: str = "application/octet-stream"
    cid: Optional[str] = None  # Content-ID for inline attachments


@dataclass
class EmailTemplateConfig:
    name: str
    data: Dict[str, Any] = field(default_factory=dict)
    layout: Optional[str] = None


@dataclass
class EmailMessage:
    to: RecipientInput
    subject: str
    from_address: Optional[Union[str, EmailAddress]] = None
    cc: Optional[RecipientInput] = None
    bcc: Optional[RecipientInput] = None
    reply_to: Optional[Union[str, EmailAddress]] = None
    text: Optional[str] = None
    html: Optional[str] = None
    template: Optional[EmailTemplateConfig] = None
    attachments: Optional[List[Attachment]] = None
    headers: Optional[Dict[str, str]] = None
    tags: Optional[Dict[str, str]] = None


@dataclass
class NormalizedEmailMessage:
    to: List[EmailAddress]
    from_address: EmailAddress
    subject: str
    html: str
    cc: Optional[List[EmailAddress]] = None
    bcc: Optional[List[EmailAddress]] = None
    reply_to: Optional[EmailAddress] = None
    text: Optional[str] = None
    attachments: Optional[List[Attachment]] = None
    headers: Optional[Dict[str, str]] = None
    tags: Optional[Dict[str, str]] = None


@dataclass
class SendEmailResult:
    success: bool = True
    message_id: str = ""
    provider: str = ""
    timestamp: datetime = field(default_factory=datetime.now)
    recipient_count: int = 0
    raw_response: Optional[Any] = None


class EmailProviderError(Exception):
    """Custom error distinguishing transient network errors from permanent client errors."""

    def __init__(
        self,
        message: str,
        provider: str = "unknown",
        is_transient: bool = False,
        status_code: Optional[int] = None,
        original_error: Optional[Exception] = None,
    ):
        super().__init__(message)
        self.message = message
        self.provider = provider
        self.is_transient = is_transient
        self.status_code = status_code
        self.original_error = original_error

    def __str__(self) -> str:
        transient_flag = "[TRANSIENT]" if self.is_transient else "[PERMANENT]"
        code_str = f" (Status: {self.status_code})" if self.status_code else ""
        return f"[{self.provider.upper()}] {transient_flag}{code_str} {self.message}"
