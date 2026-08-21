"""
Main EmailService orchestrator for Python.
"""

import time
from typing import Any, Dict, List, Optional, Union
from .config import AppConfig, load_config
from .logger import TerminalLogger, default_logger
from .providers.base import BaseEmailProvider
from .providers.factory import EmailProviderFactory
from .retry import with_retry
from .template_engine import TemplateEngine
from .types import (
    Attachment,
    EmailAddress,
    EmailMessage,
    NormalizedEmailMessage,
    RecipientInput,
    SendEmailResult,
)
from .validator import normalize_recipient, normalize_recipients, validate_email_message


class EmailService:
    def __init__(
        self,
        provider: Optional[BaseEmailProvider] = None,
        template_engine: Optional[TemplateEngine] = None,
        logger: Optional[TerminalLogger] = None,
        config: Optional[AppConfig] = None,
    ):
        self.config = config or load_config()
        self.logger = logger or default_logger
        self.provider = provider or EmailProviderFactory.create(self.config)
        self.template_engine = template_engine or TemplateEngine()

    def verify_connection(self) -> bool:
        """Verifies connectivity to the underlying provider."""
        return self.provider.verify_connection()

    def send(self, message: EmailMessage) -> SendEmailResult:
        """Validates, compiles, and delivers an email message with automatic retry handling."""
        start_time = time.time()

        # 1. Payload validation
        validate_email_message(message)

        # 2. Recipient normalization
        to_list = normalize_recipients(message.to)
        if not to_list:
            raise ValueError("At least one valid recipient ('to') is required.")

        cc_list = normalize_recipients(message.cc)
        bcc_list = normalize_recipients(message.bcc)
        reply_to_addr = normalize_recipient(message.reply_to) if message.reply_to else None

        # 3. Sender resolution
        from_addr = (
            normalize_recipient(message.from_address)
            if message.from_address
            else EmailAddress(
                email=self.config.email_from_address,
                name=self.config.email_from_name,
            )
        )

        # 4. Template rendering
        html_body = message.html or ""
        if message.template:
            self.logger.debug(
                f"Rendering template '{message.template.name}'",
                meta={"template": message.template.name},
            )
            html_body = self.template_engine.render(
                template_name=message.template.name,
                data=message.template.data,
                layout_name=message.template.layout,
            )

        normalized = NormalizedEmailMessage(
            to=to_list,
            from_address=from_addr,
            subject=message.subject,
            html=html_body,
            cc=cc_list,
            bcc=bcc_list,
            reply_to=reply_to_addr,
            text=message.text,
            attachments=message.attachments,
            headers=message.headers,
            tags=message.tags,
        )

        recipient_count = len(normalized.to) + len(normalized.cc or []) + len(normalized.bcc or [])
        self.logger.info(
            f"Dispatching email '{normalized.subject}' via [{self.provider.name}]",
            meta={
                "provider": self.provider.name,
                "recipients": [r.email for r in normalized.to],
                "recipient_count": recipient_count,
                "has_attachments": bool(normalized.attachments and len(normalized.attachments) > 0),
            },
        )

        # 5. Dispatch with exponential backoff retries
        try:
            result = with_retry(
                operation=lambda: self.provider.send(normalized),
                max_retries=self.config.max_retries,
                base_delay_ms=self.config.retry_base_delay_ms,
                max_delay_ms=self.config.retry_max_delay_ms,
                logger=self.logger,
            )

            elapsed_ms = int((time.time() - start_time) * 1000)
            self.logger.info(
                f"Email successfully delivered: [ID: {result.message_id}] ({elapsed_ms}ms)",
                meta={
                    "message_id": result.message_id,
                    "provider": result.provider,
                    "recipient_count": result.recipient_count,
                    "duration_ms": elapsed_ms,
                },
            )
            return result
        except Exception as e:
            elapsed_ms = int((time.time() - start_time) * 1000)
            self.logger.error(
                f"Failed to send email after retry policy ({elapsed_ms}ms)",
                error=e,
                meta={"subject": normalized.subject, "provider": self.provider.name},
            )
            raise e
