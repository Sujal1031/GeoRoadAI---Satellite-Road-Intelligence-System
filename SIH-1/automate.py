#!/usr/bin/env python3
"""
Cross-platform automated runner script.
Run simply with:
    python automate.py
"""

import os
import sys
import subprocess


def clear_screen():
    os.system("cls" if os.name == "nt" else "clear")


def main():
    while True:
        clear_screen()
        print("=" * 55)
        print("          AUTOMATED EMAIL DISPATCHER (PYTHON)")
        print("=" * 55)
        print()
        print("Select an automated action:")
        print(" 1. Run Health Check (Verify Connection)")
        print(" 2. Send Quick Welcome Email")
        print(" 3. Send Quick Invoice Email (With Attachment)")
        print(" 4. Send Bulk Batch Emails (from contacts.csv)")
        print(" 5. Run Automated Test Suite")
        print(" 6. Launch Full Interactive CLI")
        print(" 0. Exit")
        print()

        choice = input("Enter choice [0-6]: ").strip()

        if choice == "1":
            subprocess.run([sys.executable, "check_health.py"])
            input("\nPress Enter to return to menu...")
        elif choice == "2":
            email = input("Enter recipient email: ").strip()
            name = input("Enter recipient name [Customer]: ").strip() or "Customer"
            if email:
                subprocess.run([sys.executable, "send_welcome.py", email, name])
            else:
                print("Email cannot be empty.")
            input("\nPress Enter to return to menu...")
        elif choice == "3":
            email = input("Enter recipient email: ").strip()
            name = input("Enter customer name [Customer]: ").strip() or "Customer"
            inv = input("Enter invoice number [INV-1001]: ").strip() or "INV-1001"
            amt = input("Enter amount [99.00]: ").strip() or "99.00"
            if email:
                subprocess.run([sys.executable, "send_invoice.py", email, name, inv, amt])
            else:
                print("Email cannot be empty.")
            input("\nPress Enter to return to menu...")
        elif choice == "4":
            subprocess.run([sys.executable, "send_batch.py", "contacts.csv", "welcome", "1.5"])
            input("\nPress Enter to return to menu...")
        elif choice == "5":
            subprocess.run([sys.executable, "test_email_service.py"])
            input("\nPress Enter to return to menu...")
        elif choice == "6":
            subprocess.run([sys.executable, "main.py"])
            input("\nPress Enter to return to menu...")
        elif choice in ("0", "exit", "q"):
            print("\nExiting. Goodbye!")
            break
        else:
            print("\nInvalid choice. Please choose an option from 0 to 6.")
            input("\nPress Enter to try again...")


if __name__ == "__main__":
    main()
