@echo off
setlocal
REM ============================================================================
REM 03_pack_dist.bat - Pack clean ESP-IDF/CMake firmware distribution into dist/
REM Default: --dist-mode both (Strike Vault + LVGL C/H + Test API + CMake + Licenses)
REM ============================================================================
set "SCRIPT_DIR=%~dp0"
call "%SCRIPT_DIR%epd_font.bat" pack %*
exit /b %ERRORLEVEL%
