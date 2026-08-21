"""
Payload and email address validation utilities for Python Email Service.
"""

import os
import re
from typing import List, Optional, Union
from .types import Attachment, EmailAddress, EmailMessage, NormalizedEmailMessage, RecipientInput

EMAIL_REGEX = re.compile(
    r"^[a-zA-Z0-9.!#$%&'*+/=?^_`{|}~-]+@[a-zA-Z0-9](?:[a-zA-Z0-9-]{0,61}[a-zA-Z0-9])?(?:\.[a-zA-Z0-9](?:[a-zA-Z0-9-]{0,61}[a-zA-Z0-9])?)*$"
)


def validate_email_string(email: str) -> bool:
    """Checks whether the given email string is syntactically valid."""
    if not isinstance(email, str):
        return False
    return bool(EMAIL_REGEX.match(email.strip()))


def normalize_recipient(item: Union[str, EmailAddress]) -> EmailAddress:
    """Normalizes a string or EmailAddress instance into a validated EmailAddress."""
    if isinstance(item, str):
        clean_email = item.strip()
        if not validate_email_string(clean_email):
            raise ValueError(f"Invalid email address syntax: '{item}'")
        return EmailAddress(email=clean_email)

    if isinstance(item, EmailAddress):
        clean_email = item.email.strip()
        if not validate_email_string(clean_email):
            raise ValueError(f"Invalid email address syntax: '{item.email}'")
        return EmailAddress(email=clean_email, name=item.name.strip() if item.name else None)

    raise TypeError(f"Expected email string or EmailAddress object, got {type(item).__name__}")


def normalize_recipients(input_val: Optional[RecipientInput]) -> Optional[List[EmailAddress]]:
    """Converts single or multiple recipient inputs into a normalized list."""
    if not input_val:
        return None

    if isinstance(input_val, (str, EmailAddress)):
        return [normalize_recipient(input_val)]

    if isinstance(input_val, list):
        if len(input_val) == 0:
            raise ValueError("Recipient list cannot be empty.")
        return [normalize_recipient(item) for item in input_val]

    raise TypeError(f"Invalid recipient input format: {type(input_val).__name__}")


def validate_attachment(attachment: Attachment) -> None:
    """Validates attachment integrity (must have filename and either content bytes or valid filepath)."""
    if not attachment.filename or not attachment.filename.strip():
        raise ValueError("Attachment filename cannot be empty.")

    if attachment.content is None and attachment.path is None:
        raise ValueError(
            f"Attachment '{attachment.filename}' must provide either 'content' bytes or a local 'path'."
        )

    if attachment.path and not os.path.exists(attachment.path):
        raise FileNotFoundError(f"Attachment file not found at path: '{attachment.path}'")


def validate_email_message(message: EmailMessage) -> None:
    """Validates full message payload constraints."""
    if not message.to:
        raise ValueError("Email must specify at least one recipient ('to').")

    if not message.subject or not message.subject.strip():
        raise ValueError("Email subject cannot be empty.")

    if not message.text and not message.html and not message.template:
        raise ValueError("Email must include at least one of: 'text', 'html', or 'template'.")

    if message.attachments:
        for att in message.attachments:
            validate_attachment(att)
