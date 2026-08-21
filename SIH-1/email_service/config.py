"""
Configuration loader and startup validator for Email Service in Python.
"""

import os
from dataclasses import dataclass
from typing import Optional


def load_env_file(filepath: str = ".env", override: bool = True) -> None:
    """Lightweight built-in .env parser without requiring external dependencies."""
    if not os.path.exists(filepath):
        return

    try:
        with open(filepath, "r", encoding="utf-8") as f:
            for line in f:
                line = line.strip()
                if not line or line.startswith("#") or "=" not in line:
                    continue
                key, val = line.split("=", 1)
                key = key.strip()
                val = val.strip().strip("'\"")
                if override or key not in os.environ:
                    os.environ[key] = val
    except Exception as e:
        print(f"[ConfigWarning] Failed to parse .env file: {e}")


@dataclass
class AppConfig:
    node_env: str = "development"
    email_provider: str = "mock"  # "smtp" | "resend" | "mock"

    # Default sender
    email_from_address: str = "noreply@example.com"
    email_from_name: str = "Modular Email Service"
    email_reply_to: Optional[str] = None

    # SMTP Credentials
    smtp_host: Optional[str] = None
    smtp_port: int = 587
    smtp_secure: bool = False
    smtp_user: Optional[str] = None
    smtp_pass: Optional[str] = None

    # API Keys
    resend_api_key: Optional[str] = None

    # Resilience & Retries
    max_retries: int = 3
    retry_base_delay_ms: int = 1000
    retry_max_delay_ms: int = 10000

    # Logging
    log_level: str = "INFO"


def load_config(env_filepath: Optional[str] = None) -> AppConfig:
    """Loads configuration from environment variables and validates on boot."""
    if env_filepath:
        load_env_file(env_filepath, override=True)
    else:
        load_env_file()

    provider = os.getenv("EMAIL_PROVIDER", "mock").lower()
    from_addr = os.getenv("EMAIL_FROM_ADDRESS", "noreply@example.com")
    from_name = os.getenv("EMAIL_FROM_NAME", "Modular Email Service")
    reply_to = os.getenv("EMAIL_REPLY_TO")

    smtp_host = os.getenv("SMTP_HOST")
    smtp_port = int(os.getenv("SMTP_PORT", "587"))
    smtp_secure = os.getenv("SMTP_SECURE", "false").lower() in ("true", "1", "yes")
    smtp_user = os.getenv("SMTP_USER")
    smtp_pass = os.getenv("SMTP_PASS")

    resend_key = os.getenv("RESEND_API_KEY")

    max_retries = int(os.getenv("EMAIL_MAX_RETRIES", "3"))
    base_delay = int(os.getenv("EMAIL_RETRY_BASE_DELAY_MS", "1000"))
    max_delay = int(os.getenv("EMAIL_RETRY_MAX_DELAY_MS", "10000"))
    log_level = os.getenv("LOG_LEVEL", "INFO").upper()

    # Validate provider-specific requirements
    errors = []
    if provider == "smtp":
        if not smtp_host:
            errors.append("SMTP_HOST is required when EMAIL_PROVIDER is 'smtp'")
        if not smtp_user:
            errors.append("SMTP_USER is required when EMAIL_PROVIDER is 'smtp'")
        if not smtp_pass:
            errors.append("SMTP_PASS is required when EMAIL_PROVIDER is 'smtp'")
    elif provider == "resend":
        if not resend_key:
            errors.append("RESEND_API_KEY is required when EMAIL_PROVIDER is 'resend'")

    if errors:
        raise ValueError(
            "[EmailConfigError] Missing required environment variables:\n"
            + "\n".join(f"  - {err}" for err in errors)
        )

    return AppConfig(
        node_env=os.getenv("NODE_ENV", "development"),
        email_provider=provider,
        email_from_address=from_addr,
        email_from_name=from_name,
        email_reply_to=reply_to,
        smtp_host=smtp_host,
        smtp_port=smtp_port,
        smtp_secure=smtp_secure,
        smtp_user=smtp_user,
        smtp_pass=smtp_pass,
        resend_api_key=resend_key,
        max_retries=max_retries,
        retry_base_delay_ms=base_delay,
        retry_max_delay_ms=max_delay,
        log_level=log_level,
    )
