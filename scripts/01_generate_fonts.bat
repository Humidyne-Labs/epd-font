@echo off
setlocal
REM ============================================================================
REM 01_generate_fonts.bat - Generate epd-font v3.0.0 font assets from masters/
REM Runs: precondition -> designspaces -> build (forwards any extra CLI flags)
REM ============================================================================
set "SCRIPT_DIR=%~dp0"
call "%SCRIPT_DIR%epd_font.bat" precondition %*
if errorlevel 1 exit /b %ERRORLEVEL%
call "%SCRIPT_DIR%epd_font.bat" designspaces %*
if errorlevel 1 exit /b %ERRORLEVEL%
call "%SCRIPT_DIR%epd_font.bat" build %*
exit /b %ERRORLEVEL%
