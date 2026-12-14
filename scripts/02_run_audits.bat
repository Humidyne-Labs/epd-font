@echo off
setlocal
REM ============================================================================
REM 02_run_audits.bat - Run Topology & Anti-Confusable audits and 4x proofs
REM ============================================================================
set "SCRIPT_DIR=%~dp0"
call "%SCRIPT_DIR%epd_font.bat" proofs %*
exit /b %ERRORLEVEL%
