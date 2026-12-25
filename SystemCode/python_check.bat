@echo off
setlocal
cd /d "%~dp0"

echo Checking for Python installation...

:: Check if Python is installed
python --version >nul 2>&1
if %ERRORLEVEL% EQU 0 (
    echo Python is already installed.
    goto :INSTALL_PACKAGES
)

echo Python is not installed. Installing Python...

:: Create a temporary directory
set "INSTALLER_DIR=%TEMP%\intelliticket_python_installer"
mkdir "%INSTALLER_DIR%" 2>nul

:: Download Python installer
echo Downloading Python installer...
powershell -Command "(New-Object Net.WebClient).DownloadFile('https://www.python.org/ftp/python/3.12.10/python-3.12.10-amd64.exe', '%INSTALLER_DIR%\python_installer.exe')"

if not exist "%INSTALLER_DIR%\python_installer.exe" (
    echo Failed to download Python installer.
    goto :FAILED
)

:: Install Python silently with standard options
echo Installing Python...
"%INSTALLER_DIR%\python_installer.exe" /quiet InstallAllUsers=1 PrependPath=1 Include_test=0
rmdir /s /q "%INSTALLER_DIR%" 2>nul

:: The installer adds Python to PATH, but only new windows see that
set "PATH=%ProgramFiles%\Python312;%ProgramFiles%\Python312\Scripts;%PATH%"

:: Verify installation
echo Verifying Python installation...
python --version >nul 2>&1
if %ERRORLEVEL% NEQ 0 (
    echo Python installation may have failed. Please install it from https://www.python.org/downloads/ and run this again.
    goto :FAILED
)
echo Python was successfully installed.
set "NEW_PYTHON=1"

:INSTALL_PACKAGES
echo Installing required packages. This can take a while...
python -m pip install --upgrade pip || goto :FAILED
python -m pip install -r requirements.txt -r requirements2.txt || goto :FAILED
python -m pip install frozendict==2.4.6 || goto :FAILED

echo.
echo Done.
if defined NEW_PYTHON echo Close this window and open a new one before the next step, so that it can find Python.
pause
exit /b 0

:FAILED
echo.
echo The setup did not finish. The lines above say why.
pause
exit /b 1
