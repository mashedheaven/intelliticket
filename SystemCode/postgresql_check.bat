@echo off
setlocal

echo Checking for PostgreSQL installation...

:: Check if PostgreSQL is already installed. Its installer doesn't add psql to PATH, so look in its folder too.
where psql >nul 2>&1
if %ERRORLEVEL% EQU 0 (
    echo PostgreSQL is already installed.
    goto :DONE
)
if exist "%ProgramFiles%\PostgreSQL\*" (
    echo PostgreSQL is already installed in "%ProgramFiles%\PostgreSQL".
    goto :DONE
)

echo PostgreSQL is not installed. Installing PostgreSQL...

:: Create a temporary directory
set "INSTALLER_DIR=%TEMP%\intelliticket_postgresql_installer"
mkdir "%INSTALLER_DIR%" 2>nul

:: Set PostgreSQL version and download URL
set "PG_VERSION=17.4"
set "PG_INSTALLER=postgresql-%PG_VERSION%-1-windows-x64.exe"
set "DOWNLOAD_URL=https://get.enterprisedb.com/postgresql/%PG_INSTALLER%"

:: Download PostgreSQL installer
echo Downloading PostgreSQL installer...
powershell -Command "(New-Object Net.WebClient).DownloadFile('%DOWNLOAD_URL%', '%INSTALLER_DIR%\%PG_INSTALLER%')"

if not exist "%INSTALLER_DIR%\%PG_INSTALLER%" (
    echo Failed to download PostgreSQL installer.
    goto :FAILED
)

:: Install PostgreSQL silently
echo Installing PostgreSQL %PG_VERSION%...
"%INSTALLER_DIR%\%PG_INSTALLER%" --mode unattended --unattendedmodeui none --superpassword "postgres" --serverport 5432
rmdir /s /q "%INSTALLER_DIR%" 2>nul

:: Verify installation
echo Verifying PostgreSQL installation...
if not exist "%ProgramFiles%\PostgreSQL\17\bin\psql.exe" (
    echo PostgreSQL installation may have failed.
    goto :FAILED
)
echo PostgreSQL was successfully installed.

:DONE
echo Done. Run db_setup.bat next.
pause
exit /b 0

:FAILED
echo.
echo Please install PostgreSQL 17 from https://www.postgresql.org/download/windows/ with the password "postgres".
pause
exit /b 1
