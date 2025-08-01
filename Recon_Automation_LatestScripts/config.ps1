# PowerShell Configuration File
# This file contains centralized configuration for paths

# Get the directory where this config file is located
$SCRIPT_DIR = Split-Path -Parent $MyInvocation.MyCommand.Definition

# Path Configuration - Dynamic relative paths
$PATHS = @{
    'BASE_DIRECTORY' = $SCRIPT_DIR
    'INPUT_FILES' = Join-Path $SCRIPT_DIR "Input_files" 
    'OUTPUT_FILES' = Join-Path $SCRIPT_DIR "Output_Files"
}

# Function to get path by key
function Get-ConfigPath {
    param(
        [string]$PathKey
    )
    return $PATHS[$PathKey]
}

# Make variables available to calling scripts (no Export-ModuleMember needed for .ps1 files)
# When this file is dot-sourced with ". .\config.ps1", all variables and functions become available