#!/usr/bin/env python3
"""
Interactive and CLI Terminal Interface for Modular Email Service.
Run directly from terminal:
    python main.py
Or with CLI arguments:
    python main.py --to user@example.com --subject "Hello" --text "World" --provider mock
"""

import argparse
import os
import sys
import unittest
from datetime import datetime

from email_service import (
    AppConfig,
    Attachment,
    EmailAddress,
    EmailMessage,
    EmailProviderError,
    EmailService,
    EmailTemplateConfig,
    MockEmailProvider,
    TerminalLogger,
    load_config,
)


def print_banner():
    banner = r"""
  ╔══════════════════════════════════════════════════════════════════╗
  ║                MODULAR EMAIL SERVICE CLI                         ║
  ║        Clean Architecture • Adapter Pattern • Python 3           ║
  ╚══════════════════════════════════════════════════════════════════╝
"""
    print("\033[36m" + banner + "\033[0m")


def run_interactive_welcome(service: EmailService, mock_provider: MockEmailProvider):
    print("\n\033[33m--- [Option 1] Send Welcome Email with Dynamic Template ---\033[0m")
    name = input("Enter recipient name [Alice]: ").strip() or "Alice"
    email = input("Enter recipient email [alice@example.com]: ").strip() or "alice@example.com"

    msg = EmailMessage(
        to=EmailAddress(name=name, email=email),
        subject=f"Welcome, {name}!",
        template=EmailTemplateConfig(
            name="welcome",
            layout="layout",
            data={
                "name": name,
                "appName": "Our Platform",
                "companyName": "Our Organization",
                "activationUrl": "https://example.com/activate?token=user_token_9921",
                "supportEmail": "support@example.com",
                "currentYear": datetime.now().year,
                "features": [
                    "Plug-and-play email provider adapters (SMTP, Resend, Mock)",
                    "Exponential backoff & jitter resilience for network drops",
                    "Dynamic HTML templating with conditional and loop blocks",
                    "Rich attachments (file paths & in-memory byte buffers)",
                ],
            },
        ),
    )

    result = service.send(msg)
    print(f"\n\033[32m✔ Email dispatched successfully!\033[0m")
    print(f"  • Message ID: {result.message_id}")
    print(f"  • Provider: {result.provider}")
    print(f"  • Recipients: {result.recipient_count}")

    if service.provider.name == "mock" and mock_provider.sent_messages:
        latest = mock_provider.sent_messages[-1]
        print(f"\n\033[34m[Mock Store Inspection]\033[0m")
        print(f"To: {[r.formatted() for r in latest.to]}")
        print(f"Subject: {latest.subject}")
        print(f"HTML Preview (first 250 chars):\n{latest.html[:250]}...\n")


def run_interactive_attachment(service: EmailService, mock_provider: MockEmailProvider):
    print("\n\033[33m--- [Option 2] Send Email with Buffer & File Attachments ---\033[0m")
    email = input("Enter recipient email [billing@acmecorp.com]: ").strip() or "billing@acmecorp.com"

    # Create in-memory CSV buffer
    csv_bytes = b"InvoiceID,Date,Item,Amount\nINV-2026-901,2026-08-17,Cloud Pro Subscription,99.00\n"
    # Create in-memory PDF buffer
    pdf_bytes = b"%PDF-1.4 Mock invoice binary data for testing..."

    msg = EmailMessage(
        to=email,
        cc="finance@acmecorp.com",
        subject="Invoice #INV-2026-901 Receipt",
        template=EmailTemplateConfig(
            name="invoice",
            layout="layout",
            data={
                "customerName": "Acme Corp Ltd.",
                "companyName": "Our Organization",
                "invoiceNumber": "INV-2026-901",
                "date": datetime.now().strftime("%B %d, %Y"),
                "currentYear": datetime.now().year,
                "items": [
                    {"description": "Dedicated Enterprise Service", "quantity": 1, "amount": "99.00"},
                ],
                "totalAmount": "99.00",
            },
        ),
        attachments=[
            Attachment(filename="invoice-INV-2026-901.pdf", content=pdf_bytes, content_type="application/pdf"),
            Attachment(filename="statement.csv", content=csv_bytes, content_type="text/csv"),
        ],
    )

    result = service.send(msg)
    print(f"\n\033[32m✔ Email with 2 attachments dispatched successfully!\033[0m")
    print(f"  • Message ID: {result.message_id}")
    print(f"  • Attachments: {[att.filename for att in msg.attachments]}\n")


def run_interactive_custom(service: EmailService):
    print("\n\033[33m--- [Option 3] Send Custom Transactional Email ---\033[0m")
    to = input("To Email: ").strip()
    if not to:
        print("\033[31mError: Recipient cannot be empty.\033[0m")
        return

    subject = input("Subject: ").strip() or "Notification from Terminal"
    body = input("Body Text: ").strip() or "This is a test notification from the terminal email service."
    attach_path = input("Attach file path (optional, press Enter to skip): ").strip()

    attachments = []
    if attach_path:
        if os.path.exists(attach_path):
            filename = os.path.basename(attach_path)
            attachments.append(Attachment(filename=filename, path=attach_path))
            print(f"Attached file: {attach_path}")
        else:
            print(f"\033[31mWarning: File '{attach_path}' not found. Skipping attachment.\033[0m")

    msg = EmailMessage(
        to=to,
        subject=subject,
        text=body,
        html=f"<p>{body}</p>",
        attachments=attachments if attachments else None,
    )

    try:
        result = service.send(msg)
        print(f"\n\033[32m✔ Email delivered! [Message ID: {result.message_id}]\033[0m\n")
    except Exception as e:
        print(f"\n\033[31m✖ Error delivering email: {e}\033[0m\n")


def run_interactive_retry_simulation(logger: TerminalLogger):
    print("\n\033[33m--- [Option 4] Simulate Network Outage & Exponential Backoff Retries ---\033[0m")
    print("Configuring MockProvider to simulate 2 consecutive network 503 drops before succeeding on 3rd attempt...")

    mock_provider = MockEmailProvider()
    mock_provider.simulate_failures(count=2)

    config = AppConfig(
        email_provider="mock",
        max_retries=3,
        retry_base_delay_ms=300,
        retry_max_delay_ms=2000,
    )

    service = EmailService(provider=mock_provider, logger=logger, config=config)

    msg = EmailMessage(
        to="resilience.test@example.com",
        subject="Resilience Verification",
        text="Verifying retry policy resilience under network disruption.",
    )

    result = service.send(msg)
    print(f"\n\033[32m✔ Service recovered gracefully and sent email on attempt #3! [ID: {result.message_id}]\033[0m\n")


def run_unit_tests():
    print("\n\033[33m--- [Option 5] Running Automated Test Suite (unittest) ---\033[0m\n")
    loader = unittest.TestLoader()
    suite = loader.discover(".", pattern="test_*.py")
    runner = unittest.TextTestRunner(verbosity=2)
    runner.run(suite)


def run_setup_wizard() -> AppConfig:
    print("\n\033[33m═══════════════════════════════════════════════════════════════\033[0m")
    print("\033[1m           🔧 REAL EMAIL SENDER CONFIGURATION WIZARD          \033[0m")
    print("\033[33m═══════════════════════════════════════════════════════════════\033[0m")
    print("Choose your email provider:")
    print("  [1] Gmail (Requires a Google 'App Password')")
    print("  [2] Outlook / Office 365")
    print("  [3] Mailtrap (Safe testing sandbox)")
    print("  [4] Custom SMTP Server")
    print("  [5] Resend API")
    print("  [0] Cancel")

    sub_choice = input("\nSelect provider [1-5]: ").strip()

    env_lines = [
        "# Generated by Email Service Setup Wizard",
        "NODE_ENV=development",
    ]

    if sub_choice == "1":
        print("\n\033[36m💡 How to get a Gmail App Password:\033[0m")
        print("  1. Go to https://myaccount.google.com/apppasswords")
        print("  2. Create an App name (e.g., 'EmailCLI')")
        print("  3. Copy the 16-letter password (e.g., 'abcd efgh ijkl mnop')\n")

        email_user = input("Your Gmail Address: ").strip()
        app_pass = input("Your 16-character App Password: ").strip().replace(" ", "")
        sender_name = input("Sender Name [Modular Email]: ").strip() or "Modular Email"

        if not email_user or not app_pass:
            print("\033[31mSetup cancelled: Email and password are required.\033[0m\n")
            return load_config()

        env_lines.extend([
            "EMAIL_PROVIDER=smtp",
            "SMTP_HOST=smtp.gmail.com",
            "SMTP_PORT=587",
            "SMTP_SECURE=false",
            f"SMTP_USER={email_user}",
            f"SMTP_PASS={app_pass}",
            f"EMAIL_FROM_ADDRESS={email_user}",
            f"EMAIL_FROM_NAME={sender_name}",
        ])

    elif sub_choice == "2":
        email_user = input("Your Outlook / Office 365 Email: ").strip()
        password = input("Your Password: ").strip()
        sender_name = input("Sender Name [Modular Email]: ").strip() or "Modular Email"

        env_lines.extend([
            "EMAIL_PROVIDER=smtp",
            "SMTP_HOST=smtp.office365.com",
            "SMTP_PORT=587",
            "SMTP_SECURE=false",
            f"SMTP_USER={email_user}",
            f"SMTP_PASS={password}",
            f"EMAIL_FROM_ADDRESS={email_user}",
            f"EMAIL_FROM_NAME={sender_name}",
        ])

    elif sub_choice == "3":
        host = input("Mailtrap SMTP Host [sandbox.smtp.mailtrap.io]: ").strip() or "sandbox.smtp.mailtrap.io"
        port = input("Mailtrap Port [2525]: ").strip() or "2525"
        user = input("Mailtrap Username: ").strip()
        pwd = input("Mailtrap Password: ").strip()
        from_email = input("From Email [test@example.com]: ").strip() or "test@example.com"

        env_lines.extend([
            "EMAIL_PROVIDER=smtp",
            f"SMTP_HOST={host}",
            f"SMTP_PORT={port}",
            "SMTP_SECURE=false",
            f"SMTP_USER={user}",
            f"SMTP_PASS={pwd}",
            f"EMAIL_FROM_ADDRESS={from_email}",
            "EMAIL_FROM_NAME=Test Sender",
        ])

    elif sub_choice == "4":
        host = input("SMTP Host: ").strip()
        port = input("SMTP Port [587]: ").strip() or "587"
        secure = input("Use SSL/TLS port 465? (y/n) [n]: ").strip().lower() == "y"
        user = input("SMTP Username: ").strip()
        pwd = input("SMTP Password: ").strip()
        from_email = input("Sender Email Address: ").strip()
        from_name = input("Sender Display Name: ").strip() or "Email Service"

        env_lines.extend([
            "EMAIL_PROVIDER=smtp",
            f"SMTP_HOST={host}",
            f"SMTP_PORT={port}",
            f"SMTP_SECURE={'true' if secure else 'false'}",
            f"SMTP_USER={user}",
            f"SMTP_PASS={pwd}",
            f"EMAIL_FROM_ADDRESS={from_email}",
            f"EMAIL_FROM_NAME={from_name}",
        ])

    elif sub_choice == "5":
        api_key = input("Resend API Key (re_...): ").strip()
        from_email = input("Verified Domain From Email (e.g. hello@yourdomain.com): ").strip()

        env_lines.extend([
            "EMAIL_PROVIDER=resend",
            f"RESEND_API_KEY={api_key}",
            f"EMAIL_FROM_ADDRESS={from_email}",
            "EMAIL_FROM_NAME=Resend Sender",
        ])

    else:
        print("\033[33mSetup cancelled.\033[0m\n")
        return load_config()

    with open(".env", "w", encoding="utf-8") as f:
        f.write("\n".join(env_lines) + "\n")

    print("\n\033[32m✔ .env configuration saved successfully!\033[0m")
    new_config = load_config()

    # Test connectivity immediately
    try:
        from email_service.providers.factory import EmailProviderFactory
        test_provider = EmailProviderFactory.create(new_config)
        print("\033[36mTesting server connection...\033[0m")
        test_provider.verify_connection()
        print("\033[32m✔ Connection test succeeded! Real emails are now active.\033[0m\n")
    except Exception as e:
        print(f"\033[31m✖ Connection warning: {e}\033[0m\n")

    return new_config


def interactive_cli():
    print_banner()

    try:
        config = load_config()
    except Exception:
        config = AppConfig(email_provider="mock")

    logger = TerminalLogger(level=config.log_level)
    mock_provider = MockEmailProvider()

    def get_active_provider(cfg: AppConfig):
        if cfg.email_provider == "smtp":
            from email_service.providers.smtp_provider import SmtpEmailProvider
            return SmtpEmailProvider(
                host=cfg.smtp_host or "localhost",
                port=cfg.smtp_port,
                user=cfg.smtp_user,
                password=cfg.smtp_pass,
                use_ssl=cfg.smtp_secure,
            )
        elif cfg.email_provider == "resend":
            from email_service.providers.resend_provider import ResendEmailProvider
            return ResendEmailProvider(api_key=cfg.resend_api_key or "")
        return mock_provider

    active_provider = get_active_provider(config)
    service = EmailService(provider=active_provider, logger=logger, config=config)

    while True:
        print("\033[1mMain Menu:\033[0m")
        if active_provider.name == "mock":
            print("  Provider Status: \033[33m[MOCK MODE - Emails NOT sent to real inboxes]\033[0m")
        else:
            print(f"  Provider Status: \033[32m[LIVE: {active_provider.name.upper()} - Emails WILL be delivered]\033[0m")

        print("  [1] Send Welcome Email (Dynamic HTML Template)")
        print("  [2] Send Invoice Email (With CSV & PDF Attachments)")
        print("  [3] Send Custom Email (Interactive Prompt)")
        print("  [4] Simulate Network Failure & Auto-Retry Backoff")
        print("  [5] Run Automated Unit Tests")
        print("  [6] 🔧 Setup Real Email Provider (Gmail / Outlook / SMTP / Resend)")
        print("  [7] Toggle Active Provider (Mock <-> Live)")
        print("  [0] Exit")

        choice = input("\nEnter choice [0-7]: ").strip()

        if choice == "1":
            run_interactive_welcome(service, mock_provider)
        elif choice == "2":
            run_interactive_attachment(service, mock_provider)
        elif choice == "3":
            run_interactive_custom(service)
        elif choice == "4":
            run_interactive_retry_simulation(logger)
        elif choice == "5":
            run_unit_tests()
        elif choice == "6":
            config = run_setup_wizard()
            active_provider = get_active_provider(config)
            service = EmailService(provider=active_provider, logger=logger, config=config)
        elif choice == "7":
            if active_provider.name == "mock":
                if not config.smtp_host or not config.smtp_user:
                    print("\033[31mCannot switch: No real SMTP credentials found. Use option [6] to configure.\033[0m\n")
                else:
                    config.email_provider = "smtp"
                    active_provider = get_active_provider(config)
                    service = EmailService(provider=active_provider, logger=logger, config=config)
                    print(f"\033[32mSwitched to LIVE SMTP ({config.smtp_host})\033[0m\n")
        elif choice in ("0", "exit", "q"):
            print("\n\033[36mGoodbye!\033[0m\n")
            break
        else:
            print("\033[31mInvalid choice. Please choose an option from 0 to 7.\033[0m\n")


def parse_args_and_run():
    parser = argparse.ArgumentParser(description="Modular Email Service CLI")
    parser.add_argument("--to", help="Recipient email address", type=str)
    parser.add_argument("--subject", help="Email subject", type=str)
    parser.add_argument("--text", help="Plain text message body", type=str)
    parser.add_argument("--html", help="HTML message body", type=str)
    parser.add_argument("--provider", help="Email provider ('mock', 'smtp', 'resend')", default="mock")
    parser.add_argument("--attach", help="Path to file attachment", type=str)
    parser.add_argument("--test", help="Run unit test suite and exit", action="store_true")

    args = parser.parse_args()

    if args.test:
        run_unit_tests()
        return

    if not args.to or not args.subject:
        # Launch interactive terminal mode
        interactive_cli()
        return

    # CLI Direct dispatch mode
    config = load_config()
    config.email_provider = args.provider
    logger = TerminalLogger(level=config.log_level)
    service = EmailService(logger=logger, config=config)

    attachments = []
    if args.attach:
        if os.path.exists(args.attach):
            attachments.append(Attachment(filename=os.path.basename(args.attach), path=args.attach))
        else:
            print(f"Error: Attachment file '{args.attach}' does not exist.", file=sys.stderr)
            sys.exit(1)

    msg = EmailMessage(
        to=args.to,
        subject=args.subject,
        text=args.text,
        html=args.html or (f"<p>{args.text}</p>" if args.text else None),
        attachments=attachments if attachments else None,
    )

    result = service.send(msg)
    print(f"Successfully sent email [ID: {result.message_id}] via {result.provider}")


if __name__ == "__main__":
    parse_args_and_run()
