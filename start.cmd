@echo off
if not exist "%~dp0docs\index.html" (
  echo Please extract the complete ZIP before starting.
  pause
  exit /b 1
)
start "" "%~dp0docs\index.html"
