@echo off
setlocal
cd /d "%~dp0"

if not exist "venv\Scripts\python.exe" (
    echo [ERROR] Virtual environment not found in venv\Scripts\python.exe
    echo Please run:
    echo   python -m venv venv
    echo   venv\Scripts\python.exe -m pip install -r requirements.txt
    pause
    exit /b 1
)

if not exist ".env" (
    if exist ".env.example" (
        copy ".env.example" ".env" >nul
        echo [INFO] Created .env from .env.example.
        echo Please edit .env and set your BOT_TOKEN and ADMIN_IDS, then run start.bat again.
        pause
        exit /b 1
    ) else (
        echo [ERROR] .env file is missing.
        pause
        exit /b 1
    )
)

echo Starting Russian Unlocked Telegram Bot...
"venv\Scripts\python.exe" main.py
if errorlevel 1 (
    echo.
    echo [ERROR] Bot exited with an error.
    pause
)
