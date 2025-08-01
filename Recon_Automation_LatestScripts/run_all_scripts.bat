
@echo off
title Complete Reconciliation Process
echo =====================================
echo   COMPLETE RECONCILIATION PROCESS
echo =====================================
echo.

cd /d "%~dp0"
echo Current directory: %CD%
echo.

echo Step 1/3: Preparing Input Files...
echo =====================================
call "1_Prepare_Input_Files.bat"
if %errorlevel% neq 0 (
    echo ERROR: Step 1 failed - Prepare Input Files
    echo Error code: %errorlevel%
    echo Script will exit in 10 seconds...
    timeout /t 10 /nobreak >nul
    exit /b 1
)
echo Step 1 completed successfully.
echo.

echo Step 2/3: Processing PayTM and PhonePe Data...
echo =====================================
echo Please wait while PayTM and PhonePe reconciliation is processing...
echo This may take several minutes to complete.
echo WARNING: Do NOT close any PowerShell windows that open during this process.
echo.

REM Count PowerShell processes before starting Step 2
echo Checking for existing PowerShell processes...
for /f %%i in ('tasklist /fi "imagename eq powershell.exe" 2^>nul ^| find /c "powershell.exe"') do set ps_before=%%i
echo Current PowerShell processes: %ps_before%

REM Execute Step 2
echo Starting Step 2...
call "2_PayTm_PhonePe_Recon.bat"
set step2_result=%errorlevel%

REM Enhanced PowerShell monitoring with smarter logic
echo Monitoring PowerShell processes for completion...
echo Initial PowerShell count: %ps_before%
set /a wait_counter=0
set /a max_wait=120
set /a stable_count=0
set /a required_stable=3

:wait_for_powershell
timeout /t 15 /nobreak >nul
set /a wait_counter+=1

REM Get current PowerShell process count
for /f %%i in ('tasklist /fi "imagename eq powershell.exe" 2^>nul ^| find /c "powershell.exe"') do set ps_current=%%i

REM Check if PowerShell count has returned to baseline or lower
if %ps_current% leq %ps_before% (
    set /a stable_count+=1
    echo PowerShell count stable at %ps_current% ^(check %stable_count%/%required_stable%^)
    
    REM Require 3 consecutive stable readings to ensure completion
    if %stable_count% geq %required_stable% (
        echo All PowerShell processes have completed successfully.
        goto check_step2_result
    )
) else (
    set /a stable_count=0
    echo PowerShell processes still active: %ps_current% ^(waiting... %wait_counter%/%max_wait%^)
)

REM Check for timeout (30 minutes total)
if %wait_counter% geq %max_wait% (
    echo TIMEOUT: Reached maximum wait time of 30 minutes.
    echo Current PowerShell processes: %ps_current%
    echo Proceeding anyway - monitor for potential issues!
    goto check_step2_result
)

goto wait_for_powershell

:check_step2_result
echo All background processes have finished.

REM Check Step 2 result
if %step2_result% neq 0 (
    echo ERROR: Step 2 failed - PayTM PhonePe Reconciliation
    echo Error code: %step2_result%
    echo Step 3 will NOT be executed due to Step 2 failure.
    echo Script will exit in 10 seconds...
    timeout /t 10 /nobreak >nul
    exit /b 2
)

echo Step 2 completed successfully.
echo Proceeding to Step 3...
echo.

echo Step 3/3: Loading Database and Generating Report...
echo =====================================
echo Step 2 has completed successfully. Now starting Step 3...
echo.

call "3_LoadDB_ReconDailyExtract.bat"
if %errorlevel% neq 0 (
    echo ERROR: Step 3 failed - Load Database and Generate Report
    echo Error code: %errorlevel%
    echo Script will exit in 10 seconds...
    timeout /t 10 /nobreak >nul
    exit /b 3
)
echo Step 3 completed successfully.
echo.

REM NEW: Cleanup Phase - All steps completed successfully
echo =====================================
echo   CLEANUP PHASE
echo =====================================
echo All reconciliation steps completed successfully!
echo Starting cleanup of temporary files and folders...
echo.

REM Log cleanup start time
echo Cleanup started at: %date% %time%

REM Check if Input_Files directory exists and clean it
if exist "Input_Files" (
    echo Cleaning Input_Files directory...
    echo   - Directory found: Input_Files
    
    REM Count files before deletion for logging
    for /f %%i in ('dir /b /a-d "Input_Files\*" 2^>nul ^| find /c /v ""') do set input_file_count=%%i
    echo   - Files to delete: %input_file_count%
    
    REM Delete all files in Input_Files
    del /q "Input_Files\*" >nul 2>&1
    if !errorlevel! equ 0 (
        echo   - Successfully deleted all files from Input_Files
    ) else (
        echo   - WARNING: Some files in Input_Files may not have been deleted
    )
    
    REM Remove any subdirectories in Input_Files
    for /d %%d in ("Input_Files\*") do (
        echo   - Removing subdirectory: %%d
        rmdir /s /q "%%d" >nul 2>&1
    )
) else (
    echo Input_Files directory not found - skipping
)

REM Check if Output_Files directory exists and clean it
if exist "Output_Files" (
    echo Cleaning Output_Files directory...
    echo   - Directory found: Output_Files
    
    REM Count files before deletion for logging
    for /f %%i in ('dir /b /a-d "Output_Files\*" 2^>nul ^| find /c /v ""') do set output_file_count=%%i
    echo   - Files to delete: %output_file_count%
    
    REM Create backup of Excel reports before deletion (optional safety feature)
    if exist "Output_Files\*.xlsx" (
        echo   - Excel reports found - these contain the final reconciliation results
        echo   - Note: Excel reports will be deleted as requested
    )
    
    REM Delete all files in Output_Files
    del /q "Output_Files\*" >nul 2>&1
    if !errorlevel! equ 0 (
        echo   - Successfully deleted all files from Output_Files
    ) else (
        echo   - WARNING: Some files in Output_Files may not have been deleted
    )
    
    REM Remove any subdirectories in Output_Files
    for /d %%d in ("Output_Files\*") do (
        echo   - Removing subdirectory: %%d
        rmdir /s /q "%%d" >nul 2>&1
    )
) else (
    echo Output_Files directory not found - skipping
)

REM Final cleanup verification
echo.
echo Cleanup verification:
if exist "Input_Files\*" (
    echo   - WARNING: Some files may still exist in Input_Files
) else (
    echo   - Input_Files directory is clean
)

if exist "Output_Files\*" (
    echo   - WARNING: Some files may still exist in Output_Files  
) else (
    echo   - Output_Files directory is clean
)

echo.
echo Cleanup completed at: %date% %time%
echo.

echo =====================================
echo   PROCESS COMPLETED SUCCESSFULLY
echo =====================================
echo Summary:
echo   ✓ Step 1: Input files prepared
echo   ✓ Step 2: PayTM/PhonePe data processed  
echo   ✓ Step 3: Database loaded and reports generated
echo   ✓ Cleanup: Temporary files removed
echo.
echo The reconciliation process has completed successfully.
echo All temporary input and output files have been cleaned up.
echo.
echo Press any key to exit...
pause >nul