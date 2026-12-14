@echo off
cd /d "%~dp0"
python expand_bank.py --check
if errorlevel 1 exit /b 1
echo Banco editorial validado. Para importar SOMENTE carreiras, execute python expand_bank.py --careers-only
pause
