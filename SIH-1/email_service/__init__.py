"""
Modular Email Service for Python.
"""

from .config import AppConfig, load_config
from .logger import TerminalLogger, default_logger
from .providers import (
    BaseEmailProvider,
    EmailProviderFactory,
    MockEmailProvider,
    ResendEmailProvider,
    SmtpEmailProvider,
)
from .retry import calculate_backoff, is_transient_error, with_retry
from .service import EmailService
from .template_engine import TemplateEngine
from .types import (
    Attachment,
    EmailAddress,
    EmailMessage,
    EmailProviderError,
    EmailTemplateConfig,
    NormalizedEmailMessage,
    SendEmailResult,
)
from .validator import normalize_recipient, normalize_recipients, validate_email_message

__all__ = [
    "AppConfig",
    "load_config",
    "TerminalLogger",
    "default_logger",
    "BaseEmailProvider",
    "MockEmailProvider",
    "SmtpEmailProvider",
    "ResendEmailProvider",
    "EmailProviderFactory",
    "TemplateEngine",
    "EmailService",
    "EmailAddress",
    "Attachment",
    "EmailMessage",
    "EmailTemplateConfig",
    "NormalizedEmailMessage",
    "SendEmailResult",
    "EmailProviderError",
    "with_retry",
    "calculate_backoff",
    "is_transient_error",
    "validate_email_message",
    "normalize_recipient",
    "normalize_recipients",
]
