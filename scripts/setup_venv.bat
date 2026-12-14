@echo off
setlocal
REM ============================================================================
REM setup_venv.bat - Provision isolated Python 3.12 .venv via uv
REM ============================================================================
powershell -NoProfile -ExecutionPolicy Bypass -File "%~dp0setup_venv.ps1"
exit /b %ERRORLEVEL%
