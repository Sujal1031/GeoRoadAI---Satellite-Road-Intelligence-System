"""
SMTP Email Provider adapter using Python standard library (smtplib, email.mime, ssl).
"""

import mimetypes
import os
import smtplib
import ssl
import time
import uuid
from email.header import Header
from email.mime.base import MIMEBase
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText
from email import encoders
from typing import Optional

from .base import BaseEmailProvider
from ..types import EmailAddress, EmailProviderError, NormalizedEmailMessage, SendEmailResult


class SmtpEmailProvider(BaseEmailProvider):
    def __init__(
        self,
        host: str,
        port: int = 587,
        user: Optional[str] = None,
        password: Optional[str] = None,
        use_ssl: bool = False,
        timeout_seconds: int = 30,
    ):
        self.host = host
        self.port = port
        self.user = user
        self.password = password
        self.use_ssl = use_ssl
        self.timeout_seconds = timeout_seconds

    @property
    def name(self) -> str:
        return "smtp"

    def _create_connection(self) -> smtplib.SMTP:
        """Establishes and authenticates an SMTP connection."""
        context = ssl.create_default_context()

        if self.use_ssl or self.port == 465:
            server = smtplib.SMTP_SSL(self.host, self.port, timeout=self.timeout_seconds, context=context)
        else:
            server = smtplib.SMTP(self.host, self.port, timeout=self.timeout_seconds)
            server.ehlo()
            if server.has_extn("STARTTLS"):
                server.starttls(context=context)
                server.ehlo()

        if self.user and self.password:
            server.login(self.user, self.password)

        return server

    def send(self, message: NormalizedEmailMessage) -> SendEmailResult:
        # Add standard RFC headers required by spam filters
        from email.utils import formatdate, make_msgid
        
        msg = MIMEMultipart("mixed")
        msg["Subject"] = Header(message.subject, "utf-8")
        msg["From"] = message.from_address.formatted()
        msg["To"] = ", ".join(r.formatted() for r in message.to)
        msg["Date"] = formatdate(localtime=True)
        msg["Message-ID"] = make_msgid()

        if message.cc:
            msg["Cc"] = ", ".join(r.formatted() for r in message.cc)
        if message.reply_to:
            msg["Reply-To"] = message.reply_to.formatted()

        if message.headers:
            for k, v in message.headers.items():
                msg[k] = v

        # Prepare Alternative container for text and HTML parts
        body_part = MIMEMultipart("alternative")
        if message.text:
            body_part.attach(MIMEText(message.text, "plain", "utf-8"))
        if message.html:
            body_part.attach(MIMEText(message.html, "html", "utf-8"))
        msg.attach(body_part)

        # Process attachments
        if message.attachments:
            for att in message.attachments:
                part = None
                content_type = att.content_type or "application/octet-stream"
                maintype, subtype = content_type.split("/", 1) if "/" in content_type else ("application", "octet-stream")

                part = MIMEBase(maintype, subtype)
                if att.content is not None:
                    part.set_payload(att.content)
                elif att.path:
                    with open(att.path, "rb") as f:
                        part.set_payload(f.read())

                encoders.encode_base64(part)
                part.add_header("Content-Disposition", f'attachment; filename="{att.filename}"')
                if att.cid:
                    part.add_header("Content-ID", f"<{att.cid}>")
                msg.attach(part)

        # Collect all recipient email addresses (to, cc, bcc)
        all_recipients = [r.email for r in message.to]
        if message.cc:
            all_recipients.extend(r.email for r in message.cc)
        if message.bcc:
            all_recipients.extend(r.email for r in message.bcc)

        try:
            with self._create_connection() as server:
                server.sendmail(message.from_address.email, all_recipients, msg.as_string())

            return SendEmailResult(
                success=True,
                message_id=f"smtp-{int(time.time())}-{uuid.uuid4().hex[:8]}",
                provider=self.name,
                recipient_count=len(all_recipients),
                raw_response={"status": "sent"},
            )
        except smtplib.SMTPResponseException as e:
            code = e.smtp_code
            # 4xx SMTP codes are transient (busy, try later), 5xx are permanent
            is_transient = 400 <= code < 500
            raise EmailProviderError(
                message=f"SMTP server error: {e.smtp_error.decode('utf-8', errors='ignore') if isinstance(e.smtp_error, bytes) else e.smtp_error}",
                provider=self.name,
                is_transient=is_transient,
                status_code=code,
                original_error=e,
            )
        except (smtplib.SMTPServerDisconnected, smtplib.SMTPConnectError, TimeoutError, OSError) as e:
            raise EmailProviderError(
                message=f"SMTP network failure: {str(e)}",
                provider=self.name,
                is_transient=True,
                original_error=e,
            )
        except Exception as e:
            raise EmailProviderError(
                message=f"SMTP dispatch failed: {str(e)}",
                provider=self.name,
                is_transient=False,
                original_error=e,
            )

    def verify_connection(self) -> bool:
        try:
            with self._create_connection() as server:
                server.noop()
            return True
        except Exception as e:
            raise EmailProviderError(
                message=f"SMTP connection test failed: {str(e)}",
                provider=self.name,
                is_transient=True,
                original_error=e,
            )
