@echo off
REM Batch file to run multiple PowerShell scripts in parallel using centralized configuration

echo Starting parallel processing of payment files...
echo ================================================

REM Run all PowerShell scripts in parallel (they will use their centralized config)
Start powershell.exe -NoProfile -ExecutionPolicy Bypass -File "Process_PayTm.ps1" -WindowStyle Hidden
Start powershell.exe -NoProfile -ExecutionPolicy Bypass -File "Process_PhonePe.ps1" -WindowStyle Hidden
Start powershell.exe -NoProfile -ExecutionPolicy Bypass -File "Process_iCloud_Payment.ps1" -WindowStyle Hidden
Start powershell.exe -NoProfile -ExecutionPolicy Bypass -File "Process_iCloud_Refund.ps1" -WindowStyle Hidden

echo All processing scripts started in parallel...
echo Each script will use the centralized configuration from config.ps1
echo Check individual PowerShell windows for progress updates.

REM Optional: Wait for user input before closing
pause