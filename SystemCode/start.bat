@echo off
cd /d "%~dp0"

echo Starting IntelliTicket. The very first start also trains the classifier, which can take half an hour or more.
python start.py
pause
