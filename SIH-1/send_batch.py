#!/usr/bin/env python3
"""
Automated Batch / Bulk Email Dispatcher from CSV.

Usage:
    python send_batch.py <recipients_csv_path> [template_name] [delay_seconds]

Example:
    python send_batch.py recipients.csv welcome 1.0
"""

import csv
import os
import sys
import time
from datetime import datetime
from email_service import EmailAddress, EmailMessage, EmailService, EmailTemplateConfig, load_config


def send_batch(csv_path: str, template_name: str = "welcome", delay_seconds: float = 1.5) -> None:
    if not os.path.exists(csv_path):
        print(f"[ERROR] CSV file '{csv_path}' not found.")
        sys.exit(1)

    try:
        config = load_config()
    except Exception:
        from email_service import AppConfig
        config = AppConfig(email_provider="mock")

    service = EmailService(config=config)

    recipients = []
    with open(csv_path, "r", encoding="utf-8-sig") as f:
        reader = csv.DictReader(f)
        for row in reader:
            email = row.get("email") or row.get("Email") or row.get("EMAIL")
            name = row.get("name") or row.get("Name") or row.get("NAME") or "Customer"
            if email and email.strip():
                clean_email = email.strip().replace("\r", "").replace("\n", "")
                clean_name = name.strip().replace("\r", "").replace("\n", "")
                recipients.append({"email": clean_email, "name": clean_name, "extra": row})

    if not recipients:
        print("[ERROR] No valid recipients found in CSV.")
        return

    print(f"\n[BATCH] Starting batch dispatch to {len(recipients)} recipients using [{service.provider.name}]...")
    success_count = 0
    failure_count = 0

    for idx, rec in enumerate(recipients, 1):
        try:
            msg = EmailMessage(
                to=EmailAddress(name=rec["name"], email=rec["email"]),
                subject=f"Important Update for {rec['name']}",
                template=EmailTemplateConfig(
                    name=template_name,
                    layout="layout",
                    data={
                        "name": rec["name"],
                        "appName": "Our Platform",
                        "companyName": "Our Organization",
                        "activationUrl": f"https://example.com/activate?email={rec['email']}",
                        "supportEmail": "support@example.com",
                        "currentYear": datetime.now().year,
                        "features": ["Personalized dynamic updates", "Enterprise reliability"],
                        **rec["extra"],
                    },
                ),
            )
            result = service.send(msg)
            print(f"  [{idx}/{len(recipients)}] [OK] Sent to {rec['email']} (ID: {result.message_id})")
            success_count += 1
        except Exception as e:
            print(f"  [{idx}/{len(recipients)}] [FAILED] For {rec['email']}: {e}")
            failure_count += 1

        if delay_seconds > 0 and idx < len(recipients):
            print(f"       Waiting {delay_seconds}s before next recipient (to prevent spam filter throttling)...")
            time.sleep(delay_seconds)

    print(f"\n[SUMMARY] Batch Complete! Successfully sent: {success_count}, Failed: {failure_count}\n")
    if service.provider.name != "mock":
        print("[NOTE] If some recipients don't see the email in their Primary Inbox:")
        print("       1. Check the Spam / Junk folder.")
        print("       2. Check the 'Promotions' or 'Updates' tab in Gmail.")
        print("       3. Verify the recipient email addresses are active and spelled correctly.\n")


if __name__ == "__main__":
    if len(sys.argv) < 2:
        print("Usage: python send_batch.py <recipients_csv_path> [template_name] [delay_seconds]")
        print("Example: python send_batch.py contacts.csv welcome 1.5")
        sys.exit(1)

    csv_file = sys.argv[1]
    tmpl = sys.argv[2] if len(sys.argv) > 2 else "welcome"
    delay = float(sys.argv[3]) if len(sys.argv) > 3 else 1.5
    send_batch(csv_file, tmpl, delay)
