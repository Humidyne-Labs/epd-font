@echo off
setlocal
REM ============================================================================
REM 02_run_audits.bat - Run GATE-01..06 audits and render proof sheets
REM ============================================================================
set "SCRIPT_DIR=%~dp0"
call "%SCRIPT_DIR%epd_font.bat" proofs %*
exit /b %ERRORLEVEL%
