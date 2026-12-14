@echo off
setlocal
REM ============================================================================
REM 01_generate_fonts.bat - Generate epd-font v4.0.0 Tile-Grammar font assets
REM Runs: build (SPEC-EPD-TILE-001 v2.0, forwards any extra CLI flags)
REM ============================================================================
set "SCRIPT_DIR=%~dp0"
call "%SCRIPT_DIR%epd_font.bat" build %*
exit /b %ERRORLEVEL%
