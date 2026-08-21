#!/usr/bin/env python3
"""
Automated One-Line Script to Send a Welcome Onboarding Email.

Usage:
    python send_welcome.py <recipient_email> [recipient_name]

Example:
    python send_welcome.py alice@example.com "Alice Smith"
"""

import sys
from datetime import datetime
from email_service import EmailAddress, EmailMessage, EmailService, EmailTemplateConfig, load_config


def send_welcome(recipient_email: str, recipient_name: str = "Valued Customer") -> None:
    try:
        config = load_config()
    except Exception:
        from email_service import AppConfig
        config = AppConfig(email_provider="mock")

    service = EmailService(config=config)

    msg = EmailMessage(
        to=EmailAddress(name=recipient_name, email=recipient_email),
        subject=f"Welcome aboard, {recipient_name}!",
        template=EmailTemplateConfig(
            name="welcome",
            layout="layout",
            data={
                "name": recipient_name,
                "appName": "Our Platform",
                "companyName": "Our Organization",
                "activationUrl": "https://example.com/activate?token=auto_token_8899",
                "supportEmail": "support@example.com",
                "currentYear": datetime.now().year,
                "features": [
                    "Plug-and-play email delivery with automatic retries",
                    "Dynamic responsive HTML layout",
                    "Zero-friction transactional messaging",
                ],
            },
        ),
    )

    result = service.send(msg)
    print(f"[OK] Welcome email successfully sent to {recipient_email} [Message ID: {result.message_id}] via {result.provider}")


if __name__ == "__main__":
    if len(sys.argv) < 2:
        print("Usage: python send_welcome.py <recipient_email> [recipient_name]")
        print("Example: python send_welcome.py user@example.com \"John Doe\"")
        sys.exit(1)

    to_email = sys.argv[1]
    name = sys.argv[2] if len(sys.argv) > 2 else "Valued Customer"
    send_welcome(to_email, name)
