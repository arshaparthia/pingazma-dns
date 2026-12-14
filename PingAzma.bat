@echo off
setlocal
set "app=%~dp0ping.py"
if not exist "%app%" set "app=%~dp0PingAzma.pyz"
where py >nul 2>nul
if errorlevel 1 (
    python "%app%"
) else (
    py -3 "%app%"
)
if errorlevel 1 if not errorlevel 130 pause
