# $HOME_DIR = "C:\Users\Arvind Siva\Desktop\Project\Recon _finals\backend\Recon_Automation_LatestScripts"
# Write-Host "HOME_DIR is set to:" $HOME_DIR

# # Set the directory containing your .zip files
# $zipFolderPath = Join-Path $HOME_DIR "Input_files"
# $extractedFolder = Join-Path $HOME_DIR "Input_files"

# # Get all .zip files in the specified folder
# $zipFiles = Get-ChildItem -Path $zipFolderPath -Filter *.zip

# # Loop through each .zip file and extract it
# foreach ($zipFile in $zipFiles) {
#     Write-Host "Extracting ZIP file: $($zipFile.Name)"
    
#     # Create a folder to extract the ZIP contents
#     $zipExtractedFolder = Join-Path $extractedFolder ($zipFile.BaseName)
#     if (-Not (Test-Path -Path $zipExtractedFolder)) {
#         New-Item -ItemType Directory -Path $zipExtractedFolder | Out-Null
#     }

#     # Step 1: Extract the ZIP file
#     Expand-Archive -Path $zipFile.FullName -DestinationPath $zipExtractedFolder

#     # Step 2: Look for a .tar file in the extracted folder
#     $tarFiles = Get-ChildItem -Path $zipExtractedFolder -Filter *.tar
#     foreach ($tarFile in $tarFiles) {
#         Write-Host "Extracting TAR file: $($tarFile.Name)"
        
#         # Create a folder to extract the TAR contents
#         $tarExtractedFolder = Join-Path $zipExtractedFolder "tar_extracted"
#         if (-Not (Test-Path -Path $tarExtractedFolder)) {
#             New-Item -ItemType Directory -Path $tarExtractedFolder | Out-Null
#         }

#         # Use the .NET API to extract the TAR file
#         Add-Type -TypeDefinition @"
# using System;
# using System.IO;
# using ICSharpCode.SharpZipLib.Tar;
# using ICSharpCode.SharpZipLib.GZip;
# public class TarExtractor
# {
#     public static void ExtractTar(string tarFile, string destinationDir)
#     {
#         using (Stream inStream = new FileStream(tarFile, FileMode.Open, FileAccess.Read))
#         using (Stream tarStream = new GZipInputStream(inStream))
#         using (TarArchive tarArchive = TarArchive.CreateInputTarArchive(tarStream))
#         {
#             tarArchive.ExtractContents(destinationDir);
#         }
#     }
# }
# "@

#         # Extract the tar file
#         [TarExtractor]::ExtractTar($tarFile.FullName, $tarExtractedFolder)

#         Write-Host "TAR file extracted to $tarExtractedFolder"
#     }
# }
# Write-Host "All files extracted successfully."


# # Get all subdirectories inside the parent directory
# $subDirs = Get-ChildItem -Path $extractedFolder -Directory

# # Loop through each subdirectory
# foreach ($subDir in $subDirs) {
#     Write-Host "Moving files from subdirectory: $($subDir.FullName)"

#     # Get all files in the current subdirectory (including sub-subdirectories)
#     $files = Get-ChildItem -Path $subDir.FullName -Recurse -File

#     # Move each file to the parent directory
#     foreach ($file in $files) {
#         # Define the destination path (parent directory)
#         $destination = Join-Path $extractedFolder ($file.BaseName + '_extracted' + $file.Extension)
        
#         # If the file already exists in the parent directory, overwrite it
#         if (Test-Path -Path $destination) {
#             Remove-Item -Path $destination -Force
#         }
        
#         # Move the file to the parent directory
#         Move-Item -Path $file.FullName -Destination $destination
#     }

#     # Step 2: After moving all files, delete the subdirectory - Using "_extracted" suffix to avoid conflit between directory name and file name
#     Write-Host "Deleting subdirectory: $($subDir.FullName)"
#     Remove-Item -Path $subDir.FullName -Recurse -Force
# }

# # Step 3: After completing extract & move all files, delete all the ZIP files
# Write-Host "Deleting ZIP Files...."
# Remove-Item -Path *.zip -Recurse -Force



# Import configuration
. .\config.ps1

$HOME_DIR = $PATHS['BASE_DIRECTORY']
Write-Host "HOME_DIR is set to:" $HOME_DIR

# Set the directory containing your .zip files
$zipFolderPath = $PATHS['INPUT_FILES']
$extractedFolder = $PATHS['INPUT_FILES']

# Get all .zip files in the specified folder
$zipFiles = Get-ChildItem -Path $zipFolderPath -Filter *.zip

# Loop through each .zip file and extract it
foreach ($zipFile in $zipFiles) {
    Write-Host "Extracting ZIP file: $($zipFile.Name)"
    
    # Create a folder to extract the ZIP contents
    $zipExtractedFolder = Join-Path $extractedFolder ($zipFile.BaseName)
    if (-Not (Test-Path -Path $zipExtractedFolder)) {
        New-Item -ItemType Directory -Path $zipExtractedFolder | Out-Null
    }

    # Step 1: Extract the ZIP file with enhanced error handling
    try {
        # Use literal path to handle special characters
        $zipFilePath = $zipFile.FullName
        $destinationPath = $zipExtractedFolder
        
        Write-Host "  Source: $zipFilePath"
        Write-Host "  Destination: $destinationPath"
        
        Expand-Archive -LiteralPath $zipFilePath -DestinationPath $destinationPath -Force -ErrorAction Stop
        Write-Host "  Successfully extracted: $($zipFile.Name)"
    }
    catch {
        Write-Host "  ERROR extracting $($zipFile.Name): $($_.Exception.Message)" -ForegroundColor Red
        Write-Host "  Skipping this file and continuing..." -ForegroundColor Yellow
        continue
    }

    # Step 2: Look for a .tar file in the extracted folder
    $tarFiles = Get-ChildItem -Path $zipExtractedFolder -Filter *.tar
    foreach ($tarFile in $tarFiles) {
        Write-Host "Extracting TAR file: $($tarFile.Name)"
        
        # Create a folder to extract the TAR contents
        $tarExtractedFolder = Join-Path $zipExtractedFolder "tar_extracted"
        if (-Not (Test-Path -Path $tarExtractedFolder)) {
            New-Item -ItemType Directory -Path $tarExtractedFolder | Out-Null
        }

        # Use the .NET API to extract the TAR file
        Add-Type -TypeDefinition @"
using System;
using System.IO;
using ICSharpCode.SharpZipLib.Tar;
using ICSharpCode.SharpZipLib.GZip;
public class TarExtractor
{
    public static void ExtractTar(string tarFile, string destinationDir)
    {
        using (Stream inStream = new FileStream(tarFile, FileMode.Open, FileAccess.Read))
        using (Stream tarStream = new GZipInputStream(inStream))
        using (TarArchive tarArchive = TarArchive.CreateInputTarArchive(tarStream))
        {
            tarArchive.ExtractContents(destinationDir);
        }
    }
}
"@

        try {
            # Extract the tar file
            [TarExtractor]::ExtractTar($tarFile.FullName, $tarExtractedFolder)
            Write-Host "TAR file extracted to $tarExtractedFolder"
        }
        catch {
            Write-Host "ERROR extracting TAR file $($tarFile.Name): $($_.Exception.Message)" -ForegroundColor Red
        }
    }
}
Write-Host "All files extracted successfully."

# Get all subdirectories inside the parent directory
$subDirs = Get-ChildItem -Path $extractedFolder -Directory

# Loop through each subdirectory
foreach ($subDir in $subDirs) {
    Write-Host "Moving files from subdirectory: $($subDir.FullName)"

    # Get all files in the current subdirectory (including sub-subdirectories)
    $files = Get-ChildItem -Path $subDir.FullName -Recurse -File

    # Move each file to the parent directory
    foreach ($file in $files) {
        try {
            # Define the destination path (parent directory)
            $destination = Join-Path $extractedFolder ($file.BaseName + '_extracted' + $file.Extension)
            
            # If the file already exists in the parent directory, overwrite it
            if (Test-Path -Path $destination) {
                Remove-Item -Path $destination -Force
            }
            
            # Move the file to the parent directory
            Move-Item -Path $file.FullName -Destination $destination -ErrorAction Stop
        }
        catch {
            Write-Host "ERROR moving file $($file.Name): $($_.Exception.Message)" -ForegroundColor Red
        }
    }

    # Step 2: After moving all files, delete the subdirectory - Using "_extracted" suffix to avoid conflict between directory name and file name
    try {
        Write-Host "Deleting subdirectory: $($subDir.FullName)"
        Remove-Item -Path $subDir.FullName -Recurse -Force -ErrorAction Stop
    }
    catch {
        Write-Host "ERROR deleting subdirectory $($subDir.Name): $($_.Exception.Message)" -ForegroundColor Red
    }
}

# Step 3: After completing extract & move all files, delete all the ZIP files
Write-Host "Deleting ZIP Files...."
try {
    Get-ChildItem -Path $zipFolderPath -Filter *.zip | Remove-Item -Force -ErrorAction Stop
    Write-Host "All ZIP files deleted successfully."
}
catch {
    Write-Host "ERROR deleting ZIP files: $($_.Exception.Message)" -ForegroundColor Red
}