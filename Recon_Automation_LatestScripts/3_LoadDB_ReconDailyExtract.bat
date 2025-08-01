@echo off
REM Sequential Python script execution using centralized configuration

echo Starting sequential processing of reconciliation scripts...
echo ============================================================

REM Data Loading Phase
echo Phase 1: Loading data into tables...
python "load2table_PhonePe.py"
python "load2table_PayTM.py"
python "load2table_iCloud_Payment.py"


REM Reconciliation Processing Phase
echo Phase 2: Processing reconciliation outcomes...
python "Update_Recon_Outcome.py"
python "Generate_Recon_Output.py"

REM Summary Generation Phase
echo Phase 3: Generating reconciliation summaries...
python "Update_Recon_Summary.py"
python "Generate_Recon_Summary.py"

echo ============================================================
echo All reconciliation scripts completed successfully!
pause