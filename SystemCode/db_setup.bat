@echo off
echo PostgreSQL Setup Automation

REM Set password as environment variable
set PGPASSWORD=postgres

REM Change directory to PostgreSQL bin folder (adjust path as needed)
set path=C:\Program Files\PostgreSQL\17\bin

REM Change postgres user password
echo Changing postgres password...
psql -U postgres -c "ALTER USER postgres WITH PASSWORD 'itmsdev123';"

REM Update environment variable to new password
set PGPASSWORD=itmsdev123

REM Create itmsdev database
echo Creating itmsdev database...
psql -U postgres -c "CREATE DATABASE itmsdev;"

REM Import the dump file into the new database
echo Importing database dump...
psql -U postgres -d itmsdev -f "sql_scripts\updated_export.dump"

echo Setup completed successfully!
pause
