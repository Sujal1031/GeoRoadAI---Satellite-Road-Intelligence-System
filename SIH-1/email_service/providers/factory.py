"""
Factory for creating email provider instances based on application configuration.
"""

from ..config import AppConfig
from .base import BaseEmailProvider
from .mock_provider import MockEmailProvider
from .smtp_provider import SmtpEmailProvider
from .resend_provider import ResendEmailProvider


class EmailProviderFactory:
    @staticmethod
    def create(config: AppConfig) -> BaseEmailProvider:
        provider_type = config.email_provider.lower()

        if provider_type == "smtp":
            return SmtpEmailProvider(
                host=config.smtp_host or "localhost",
                port=config.smtp_port,
                user=config.smtp_user,
                password=config.smtp_pass,
                use_ssl=config.smtp_secure,
            )

        if provider_type == "resend":
            if not config.resend_api_key:
                raise ValueError("RESEND_API_KEY is required to initialize ResendEmailProvider.")
            return ResendEmailProvider(api_key=config.resend_api_key)

        # Default fallback
        return MockEmailProvider()
