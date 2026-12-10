@echo off
setlocal
cd /d "%~dp0"
title SERVIDOR CCP WEB (FastAPI + HTMX)

reg add "HKCU\Console" /v QuickEdit /t REG_DWORD /d 0 /f >nul 2>&1

set "PORT=8502"
set "CCP_SERVER_MODE=true"
set "PY_CMD=python"
where python >nul 2>&1
if errorlevel 1 (
    if exist "%~dp0python\python.exe" (
        set "PY_CMD=%~dp0python\python.exe"
        set PYTHONNOUSERSITE=1
        set PYTHONPATH=
    ) else (
        echo [ERRO] Python nao encontrado.
        pause
        exit /b 1
    )
)

echo ========================================================
echo    INICIANDO SERVIDOR CENTRAL CCP WEB (PORTA %PORT%)
echo ========================================================
"%PY_CMD%" -m uvicorn web.app:app --host 0.0.0.0 --port %PORT%
pause
