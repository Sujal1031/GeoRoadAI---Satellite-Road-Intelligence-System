@echo off
cls
echo ===================================================
echo             AUTOMATED EMAIL DISPATCHER
echo ===================================================
echo.
echo Select an automated action:
echo  1. Run Health Check (Verify SMTP Connection)
echo  2. Send Quick Welcome Email
echo  3. Send Quick Invoice Email (With Attachment)
echo  4. Send Bulk Batch Emails (from contacts.csv)
echo  5. Run Automated Test Suite
echo  6. Launch Full Interactive CLI
echo  0. Exit
echo.
set /p choice="Enter choice [0-6]: "

if "%choice%"=="1" (
    python check_health.py
    pause
) else if "%choice%"=="2" (
    set /p email="Enter recipient email: "
    set /p name="Enter recipient name: "
    python send_welcome.py %email% "%name%"
    pause
) else if "%choice%"=="3" (
    set /p email="Enter recipient email: "
    set /p name="Enter customer name: "
    set /p inv="Enter invoice number (e.g. INV-1001): "
    set /p amt="Enter amount (e.g. 99.00): "
    python send_invoice.py %email% "%name%" "%inv%" %amt%
    pause
) else if "%choice%"=="4" (
    python send_batch.py contacts.csv welcome 0.5
    pause
) else if "%choice%"=="5" (
    python test_email_service.py
    pause
) else if "%choice%"=="6" (
    python main.py
) else (
    echo Exiting.
)
