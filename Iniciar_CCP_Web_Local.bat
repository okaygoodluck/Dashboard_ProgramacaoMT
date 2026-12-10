@echo off
setlocal
cd /d "%~dp0"
title CCP Web Local (FastAPI + HTMX)

reg add "HKCU\Console" /v QuickEdit /t REG_DWORD /d 0 /f >nul 2>&1

set "PORT=8010"
set "PY_CMD=%~dp0python\python.exe"
if exist "%PY_CMD%" (
    set PYTHONNOUSERSITE=1
    set PYTHONPATH=
) else (
    set "PY_CMD=python"
)

start "" "http://127.0.0.1:%PORT%"
"%PY_CMD%" -m uvicorn web.app:app --host 127.0.0.1 --port %PORT%
pause
