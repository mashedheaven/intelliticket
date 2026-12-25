@echo off
setlocal
cd /d "%~dp0"
echo PostgreSQL Setup Automation

REM The PostgreSQL installer doesn't add psql to PATH, so look for its newest version
set "PG_DIR=%ProgramFiles%\PostgreSQL"
for /f "delims=" %%V in ('dir /b /ad /on "%PG_DIR%" 2^>nul') do if exist "%PG_DIR%\%%V\bin\psql.exe" set "PG_BIN=%PG_DIR%\%%V\bin"
if defined PG_BIN set "PATH=%PG_BIN%;%PATH%"
where psql >nul 2>&1
if %ERRORLEVEL% NEQ 0 (
    echo PostgreSQL was not found. Run postgresql_check.bat first.
    goto :FAILED
)

REM The installer sets the password "postgres". The backend expects this one.
set "PGPASSWORD=itmsdev123"
psql -w -U postgres -c "SELECT 1" >nul 2>&1
if %ERRORLEVEL% EQU 0 goto :CREATE_DATABASE

REM Change postgres user password
echo Changing postgres password...
set "PGPASSWORD=postgres"
psql -w -U postgres -c "ALTER USER postgres WITH PASSWORD 'itmsdev123';"
if %ERRORLEVEL% NEQ 0 (
    echo Could not log in to PostgreSQL. Is it running, and does the user "postgres" have the password "postgres"?
    goto :FAILED
)
set "PGPASSWORD=itmsdev123"

:CREATE_DATABASE
REM Create itmsdev database
echo Creating itmsdev database...
psql -w -U postgres -c "CREATE DATABASE itmsdev;"
if %ERRORLEVEL% NEQ 0 (
    echo If the database is already there, it was left as it is.
    echo To replace it with the supplied data, delete it first. This also deletes your own tickets:
    echo     DROP DATABASE itmsdev;
    goto :FAILED
)

REM Import the dump file into the new database
echo Importing database dump...
psql -w -q -v ON_ERROR_STOP=1 -U postgres -d itmsdev -f "sql_scripts\updated_export.dump" >nul
if %ERRORLEVEL% NEQ 0 (
    echo The import failed, so the database is not complete.
    goto :FAILED
)

echo Setup completed successfully!
pause
exit /b 0

:FAILED
echo.
echo The setup did not finish. The lines above say why.
pause
exit /b 1
