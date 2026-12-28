@echo off
setlocal
chcp 65001 >nul
pushd "%~dp0"
".venv\Scripts\python.exe" -B -X utf8 app\main.py build
if not errorlevel 1 ".venv\Scripts\python.exe" -B -X utf8 app\main.py check
pause
popd
