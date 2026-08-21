#!/usr/bin/env python3
"""
Automated One-Line Script to Send an Invoice Receipt with Attachments.

Usage:
    python send_invoice.py <recipient_email> [customer_name] [invoice_number] [amount] [attachment_path]

Example:
    python send_invoice.py client@example.com "Acme Corp" "INV-2026-001" 150.00 ./invoice.pdf
"""

import os
import sys
from datetime import datetime
from email_service import Attachment, EmailAddress, EmailMessage, EmailService, EmailTemplateConfig, load_config


def send_invoice(
    recipient_email: str,
    customer_name: str = "Valued Customer",
    invoice_number: str = "INV-2026-001",
    amount: str = "99.00",
    attachment_path: str = None,
) -> None:
    try:
        config = load_config()
    except Exception:
        from email_service import AppConfig
        config = AppConfig(email_provider="mock")

    service = EmailService(config=config)

    attachments = []
    if attachment_path and os.path.exists(attachment_path):
        attachments.append(
            Attachment(
                filename=os.path.basename(attachment_path),
                path=attachment_path,
            )
        )
    else:
        # Generate sample invoice receipt buffer if no physical file provided
        sample_receipt = f"INVOICE RECEIPT\nInvoice #: {invoice_number}\nCustomer: {customer_name}\nAmount: ${amount}\nDate: {datetime.now().strftime('%Y-%m-%d')}\nStatus: PAID\n".encode("utf-8")
        attachments.append(
            Attachment(
                filename=f"{invoice_number}.txt",
                content=sample_receipt,
                content_type="text/plain",
            )
        )

    msg = EmailMessage(
        to=EmailAddress(name=customer_name, email=recipient_email),
        subject=f"Invoice Receipt #{invoice_number}",
        template=EmailTemplateConfig(
            name="invoice",
            layout="layout",
            data={
                "customerName": customer_name,
                "companyName": "Our Organization",
                "invoiceNumber": invoice_number,
                "date": datetime.now().strftime("%B %d, %Y"),
                "currentYear": datetime.now().year,
                "items": [
                    {"description": "Dedicated Enterprise Cloud Service", "quantity": 1, "amount": str(amount)},
                ],
                "totalAmount": str(amount),
            },
        ),
        attachments=attachments,
    )

    result = service.send(msg)
    print(f"[OK] Invoice email successfully sent to {recipient_email} [Message ID: {result.message_id}] via {result.provider}")


if __name__ == "__main__":
    if len(sys.argv) < 2:
        print("Usage: python send_invoice.py <recipient_email> [customer_name] [invoice_number] [amount] [attachment_path]")
        print("Example: python send_invoice.py client@example.com \"Acme Corp\" \"INV-2026-001\" 99.00")
        sys.exit(1)

    to_email = sys.argv[1]
    cust_name = sys.argv[2] if len(sys.argv) > 2 else "Valued Customer"
    inv_num = sys.argv[3] if len(sys.argv) > 3 else "INV-2026-001"
    amt = sys.argv[4] if len(sys.argv) > 4 else "99.00"
    att_path = sys.argv[5] if len(sys.argv) > 5 else None

    send_invoice(to_email, cust_name, inv_num, amt, att_path)
