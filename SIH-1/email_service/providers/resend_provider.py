"""
Resend REST API Email Provider adapter using Python standard library (urllib.request).
"""

import base64
import json
import os
import urllib.error
import urllib.request
from typing import Optional
from .base import BaseEmailProvider
from ..types import EmailProviderError, NormalizedEmailMessage, SendEmailResult


class ResendEmailProvider(BaseEmailProvider):
    def __init__(self, api_key: str, base_url: str = "https://api.resend.com"):
        self.api_key = api_key
        self.base_url = base_url

    @property
    def name(self) -> str:
        return "resend"

    def send(self, message: NormalizedEmailMessage) -> SendEmailResult:
        # Build attachment list
        attachments = []
        if message.attachments:
            for att in message.attachments:
                data_bytes = b""
                if att.content is not None:
                    data_bytes = att.content
                elif att.path and os.path.exists(att.path):
                    with open(att.path, "rb") as f:
                        data_bytes = f.read()

                attachments.append({
                    "filename": att.filename,
                    "content": base64.b64encode(data_bytes).decode("utf-8"),
                })

        payload = {
            "from": message.from_address.formatted(),
            "to": [r.email for r in message.to],
            "subject": message.subject,
            "html": message.html,
            "text": message.text,
        }

        if message.cc:
            payload["cc"] = [r.email for r in message.cc]
        if message.bcc:
            payload["bcc"] = [r.email for r in message.bcc]
        if message.reply_to:
            payload["reply_to"] = message.reply_to.formatted()
        if message.headers:
            payload["headers"] = message.headers
        if attachments:
            payload["attachments"] = attachments

        req_data = json.dumps(payload).encode("utf-8")
        req = urllib.request.Request(
            f"{self.base_url}/emails",
            data=req_data,
            headers={
                "Authorization": f"Bearer {self.api_key}",
                "Content-Type": "application/json",
                "User-Agent": "Python-Modular-Email-Service/1.0",
            },
            method="POST",
        )

        try:
            with urllib.request.urlopen(req, timeout=15) as response:
                body = json.loads(response.read().decode("utf-8"))
                return SendEmailResult(
                    success=True,
                    message_id=body.get("id", f"resend-{os.urandom(4).hex()}"),
                    provider=self.name,
                    recipient_count=len(message.to) + len(message.cc or []) + len(message.bcc or []),
                    raw_response=body,
                )
        except urllib.error.HTTPError as e:
            err_body = e.read().decode("utf-8", errors="ignore")
            is_transient = e.code == 429 or (500 <= e.code < 600)
            raise EmailProviderError(
                message=f"Resend API error ({e.code}): {err_body}",
                provider=self.name,
                is_transient=is_transient,
                status_code=e.code,
                original_error=e,
            )
        except Exception as e:
            raise EmailProviderError(
                message=f"Resend connection failure: {str(e)}",
                provider=self.name,
                is_transient=True,
                original_error=e,
            )
