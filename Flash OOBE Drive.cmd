@echo off
REM Double-click launcher for the OOBE USB flasher.
REM Runs the PowerShell flasher with execution policy bypassed, from this folder.
cd /d "%~dp0"
powershell -NoProfile -ExecutionPolicy Bypass -File "%~dp0Flash-OOBE-Drive.ps1"
