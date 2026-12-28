@echo off
setlocal
chcp 65001 >nul
pushd "%~dp0"
if not exist ".venv\Scripts\python.exe" (
  echo 请先按 README 中的环境说明恢复 Python 依赖。
  pause
  exit /b 1
)
echo 此窗口正在运行本地资料库。关闭前请完成阅读，按 Ctrl+C 可停止本窗口的服务。
".venv\Scripts\python.exe" -B -X utf8 app\main.py serve --open
if errorlevel 1 pause
popd
