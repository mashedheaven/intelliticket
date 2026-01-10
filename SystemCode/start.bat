@echo off
setlocal enabledelayedexpansion

set BACKEND_TITLE=FastAPI Backend
set FRONTEND_TITLE=Streamlit Frontend

echo Checking if ports are already in use...
powershell -Command "$r = Test-NetConnection -ComputerName localhost -Port 8000 -WarningAction SilentlyContinue; if ($r.TcpTestSucceeded) { Write-Host 'Warning: Port 8000 is already in use. Backend may fail to start.' -ForegroundColor Yellow }"
powershell -Command "$r = Test-NetConnection -ComputerName localhost -Port 8501 -WarningAction SilentlyContinue; if ($r.TcpTestSucceeded) { Write-Host 'Warning: Port 8501 is already in use. Frontend may fail to start.' -ForegroundColor Yellow }"

REM Start backend (minimized) and capture PID
echo Starting FastAPI backend...
start "!BACKEND_TITLE!" /min cmd /c "cd backend && python -m uvicorn main:app --reload" && (
    for /f "tokens=2" %%a in ('tasklist /v /fi "windowtitle eq !BACKEND_TITLE!*" ^| findstr /i "cmd.exe"') do set BACKEND_PID=%%a
)

REM Wait for backend to initialize
echo Waiting for backend to initialize (2 seconds)...
timeout /t 2 >nul
powershell -Command "$r = Test-NetConnection -ComputerName localhost -Port 8000 -WarningAction SilentlyContinue; if (-not $r.TcpTestSucceeded) { Add-Type -AssemblyName PresentationFramework; [System.Windows.MessageBox]::Show('Backend failed to start on port 8000. Check the backend window for errors.', 'Error'); exit 1 } else { Write-Host 'Backend started successfully!' -ForegroundColor Green }"

REM Start frontend (minimized) and capture PID
echo Starting Streamlit frontend...
start "!FRONTEND_TITLE!" /min cmd /c "cd chatbot && python -m streamlit run chatbot2.py" && (
    for /f "tokens=2" %%a in ('tasklist /v /fi "windowtitle eq !FRONTEND_TITLE!*" ^| findstr /i "cmd.exe"') do set FRONTEND_PID=%%a
)

echo Waiting for frontend to initialize (2 seconds)...
timeout /t 2 >nul
powershell -Command "$r = Test-NetConnection -ComputerName localhost -Port 8501 -WarningAction SilentlyContinue; if (-not $r.TcpTestSucceeded) { Add-Type -AssemblyName PresentationFramework; [System.Windows.MessageBox]::Show('Frontend failed to start on port 8501. Check the frontend window for errors.', 'Error'); exit 1 } else { Write-Host 'Frontend started successfully!' -ForegroundColor Green }"

echo All services started. You can minimize this window.
echo.
echo Press any key to stop all services and exit...
pause >nul

echo Stopping all services...
if defined BACKEND_PID taskkill /PID !BACKEND_PID! /T /F >nul 2>&1
if defined FRONTEND_PID taskkill /PID !FRONTEND_PID! /T /F >nul 2>&1
echo All services stopped.
endlocal
exit /b
