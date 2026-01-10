@echo off
setlocal enabledelayedexpansion

echo Checking for Python installation...

:: Check if Python is installed
python --version >nul 2>&1
if %ERRORLEVEL% EQU 0 (
    echo Python is already installed.
    goto :INSTALL_PACKAGES
)

:: Check if Python3 is installed (some systems use python3 command)
python3 --version >nul 2>&1
if %ERRORLEVEL% EQU 0 (
    echo Python is already installed as python3.
    goto :INSTALL_PACKAGES_PYTHON3
)

echo Python is not installed. Installing Python...

:: Create a temporary directory
set "TEMP_DIR=%TEMP%\python_installer"
mkdir "%TEMP_DIR%" 2>nul

:: Download Python installer
echo Downloading Python installer...
powershell -Command "(New-Object Net.WebClient).DownloadFile('https://www.python.org/ftp/python/3.9.13/python-3.9.13-amd64.exe', '%TEMP_DIR%\python_installer.exe')"

if not exist "%TEMP_DIR%\python_installer.exe" (
    echo Failed to download Python installer.
    goto :CLEANUP
)

:: Install Python silently with standard options
echo Installing Python...
"%TEMP_DIR%\python_installer.exe" /quiet InstallAllUsers=1 PrependPath=1 Include_test=0

:: Verify installation
echo Verifying Python installation...
timeout /t 5 /nobreak >nul
python --version >nul 2>&1
if %ERRORLEVEL% EQU 0 (
    echo Python was successfully installed.
    goto :INSTALL_PACKAGES
) else (
    echo Python installation may have failed. Please install manually.
    goto :CLEANUP
)

:INSTALL_PACKAGES
echo Installing required packages...
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
python -m pip install -r requirements2.txt
python -m pip install frozendict==2.4.6
if %ERRORLEVEL% NEQ 0 (
    echo Failed to install required packages.
    goto :CLEANUP
)
goto :CLEANUP

:INSTALL_PACKAGES_PYTHON3
echo Installing required packages using python3...
python3 -m pip install --upgrade pip
python3 -m pip install requests numpy pandas

:CLEANUP
:: Clean up temporary files
echo Cleaning up...
rmdir /s /q "%TEMP_DIR%" 2>nul

echo Done.
pause
