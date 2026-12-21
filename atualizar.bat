@echo off
setlocal
chcp 65001 >nul
powershell -NoProfile -ExecutionPolicy Bypass -File "%~dp0scripts\update.ps1" %*
set EXITCODE=%ERRORLEVEL%
echo.
if "%~1"=="" pause
exit /b %EXITCODE%
