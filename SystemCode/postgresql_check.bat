@echo off
setlocal enabledelayedexpansion

echo Checking for PostgreSQL installation...

:: Check if PostgreSQL is already installed
where psql >nul 2>&1
if %ERRORLEVEL% EQU 0 (
    echo PostgreSQL is already installed.
    goto :EOF
)

echo PostgreSQL is not installed. Installing PostgreSQL...

:: Create a temporary directory
set "TEMP_DIR=%TEMP%\postgresql_installer"
mkdir "%TEMP_DIR%" 2>nul

:: Set PostgreSQL version and download URL
set "PG_VERSION=15.4"
set "PG_INSTALLER=postgresql-%PG_VERSION%-1-windows-x64.exe"
set "DOWNLOAD_URL=https://sbp.enterprisedb.com/getfile.jsp?fileid=1259505"

:: Download PostgreSQL installer
echo Downloading PostgreSQL installer...
powershell -Command "(New-Object Net.WebClient).DownloadFile('%DOWNLOAD_URL%', '%TEMP_DIR%\%PG_INSTALLER%')"

if not exist "%TEMP_DIR%\%PG_INSTALLER%" (
    echo Failed to download PostgreSQL installer.
    goto :CLEANUP
)

:: Install PostgreSQL silently
echo Installing PostgreSQL %PG_VERSION%...
"%TEMP_DIR%\%PG_INSTALLER%" --mode unattended --unattendedmodeui none --superpassword "postgres" --serverport 5432 --locale "en" --install_runtimes 0

:: Verify installation
echo Verifying PostgreSQL installation...
timeout /t 10 /nobreak >nul
where psql >nul 2>&1
if %ERRORLEVEL% EQU 0 (
    echo PostgreSQL was successfully installed.
) else (
    echo PostgreSQL installation may have failed. Please install manually.
)

:CLEANUP
:: Clean up temporary files
echo Cleaning up...
rmdir /s /q "%TEMP_DIR%" 2>nul

echo Done