@echo off
cd /d "%~dp0"
where py >nul 2>&1
if errorlevel 1 (python -m venv .venv) else (py -3 -m venv .venv)
if errorlevel 1 goto failed
.venv\Scripts\python.exe -m pip install --upgrade pip
if errorlevel 1 goto failed
.venv\Scripts\python.exe -m pip install -r requirements.txt
if errorlevel 1 goto failed
echo Setup complete. Starting MALIBU-TOPIA...
call run.bat
exit /b
:failed
echo Setup failed. Install Python 3.11 or 3.12 and check your internet connection.
pause
