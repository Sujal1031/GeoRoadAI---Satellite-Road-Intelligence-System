#!/usr/bin/env python3
"""
Automated Email Service Health Check & Connection Verifier.

Usage:
    python check_health.py
"""

import sys
from email_service import EmailProviderFactory, TerminalLogger, load_config


def check_health() -> bool:
    logger = TerminalLogger(level="INFO")
    print("\n[HEALTH CHECK] Checking Email Service Health & Connectivity...")

    try:
        config = load_config()
    except Exception as e:
        print(f"\033[31m[ERROR] Configuration Error: {e}\033[0m")
        return False

    print(f"  * Environment: \033[36m{config.node_env}\033[0m")
    print(f"  * Active Provider: \033[35m{config.email_provider.upper()}\033[0m")
    print(f"  * Default Sender: \033[36m{config.email_from_address}\033[0m")

    if config.email_provider == "smtp":
        print(f"  * SMTP Host: \033[36m{config.smtp_host}:{config.smtp_port}\033[0m (SSL={config.smtp_secure})")
        print(f"  * SMTP User: \033[36m{config.smtp_user}\033[0m")

    provider = EmailProviderFactory.create(config)

    print("\n[CHECK] Testing server connection...")
    try:
        success = provider.verify_connection()
        if success:
            print("\033[32m[OK] Health Check PASSED: Server is online and credentials are valid!\033[0m\n")
            return True
        else:
            print("\033[31m[ERROR] Health Check FAILED: Provider returned false.\033[0m\n")
            return False
    except Exception as e:
        print(f"\033[31m[ERROR] Health Check FAILED: {e}\033[0m\n")
        return False


if __name__ == "__main__":
    passed = check_health()
    sys.exit(0 if passed else 1)
