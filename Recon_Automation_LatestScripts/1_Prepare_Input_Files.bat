@echo off
REM Batch file to run PowerShell and Python scripts with centralized configuration

REM Run PowerShell script to prepare input files
powershell.exe -NoProfile -ExecutionPolicy Bypass -File "Prepare_Input_Files.ps1"

REM Run Python script to truncate tables
python "load2table_TruncateTables.py"

REM Optional: Pause to see output (remove if running automated)
REM pause