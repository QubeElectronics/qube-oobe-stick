@echo off
REM Double-click launcher for the OOBEKEY Manager (safe, serial-only config tool).
cd /d "%~dp0"
powershell -NoProfile -ExecutionPolicy Bypass -File "%~dp0OOBEKEY-Manager.ps1"
