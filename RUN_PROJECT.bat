@echo off
setlocal
title MediCare - keep this window open
cd /d "%~dp0HospitalManagement"
set PORT=8000
set "PY=venv\Scripts\python.exe"

echo ============================================================
echo   MediCare Hospital Management  -  starting...
echo ============================================================

rem ---- 1) Python environment (built automatically the first time)
if exist "%PY%" (
    "%PY%" -c "import django, rest_framework" >nul 2>&1
    if errorlevel 1 (
        echo [setup] Environment is broken - rebuilding...
        rmdir /s /q venv
    )
)
if not exist "%PY%" (
    echo [setup] Creating Python environment ^(first time only, needs internet^)...
    py -3 -m venv venv >nul 2>&1
    if not exist "%PY%" python -m venv venv >nul 2>&1
    if not exist "%PY%" (
        echo.
        echo [ERROR] Python 3 was not found. Install it from https://www.python.org/downloads/
        echo         and TICK "Add python.exe to PATH" in the installer. Then run this file again.
        pause
        exit /b 1
    )
    "%PY%" -m pip install --upgrade pip >nul 2>&1
    "%PY%" -m pip install -r requirements.txt
    if errorlevel 1 (
        echo [setup] Trying compatible versions for older Python...
        "%PY%" -m pip install -r requirements-fallback.txt
    )
    "%PY%" -c "import django, rest_framework" >nul 2>&1
    if errorlevel 1 (
        echo.
        echo [ERROR] Could not install Django. Check your internet connection and run this file again.
        pause
        exit /b 1
    )
)

rem ---- 2) database
"%PY%" manage.py migrate --noinput
if errorlevel 1 ( echo [ERROR] Database setup failed. & pause & exit /b 1 )
"%PY%" manage.py repair_accounts >nul

rem ---- 3) demo accounts (first run only)
if not exist ".demo_setup_done" (
    echo [setup] Creating demo logins...
    "%PY%" manage.py repair_accounts --admin noor --admin-password noor123 >nul
    "%PY%" manage.py repair_accounts --admin zainab --admin-password zainab12 >nul
    "%PY%" manage.py repair_accounts --doctor doctor1 --doctor-password Doctor#12345 >nul
    "%PY%" manage.py repair_accounts --seed-demo --demo-password Doctor#12345 >nul
    echo done> .demo_setup_done
)

echo.
echo ============================================================
echo   READY.  Website:  http://127.0.0.1:%PORT%/
echo   Admin login :  noor / noor123     (or zainab / zainab12)
echo   Doctor login:  imran, farah, bilal, sana, doctor1  /  Doctor#12345
echo   Keep this window open. Close it to stop the server.
echo ============================================================
start "" "http://127.0.0.1:%PORT%/"

rem ---- 4) run; restart automatically if it ever stops
:loop
"%PY%" manage.py runserver 0.0.0.0:%PORT% --noreload
echo.
echo [%time%] Server stopped. Restarting in 3 seconds... ^(close this window to quit^)
timeout /t 3 /nobreak >nul
goto loop
