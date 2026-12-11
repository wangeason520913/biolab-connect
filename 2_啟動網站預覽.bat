@echo off
chcp 65001 >nul
cd /d "%~dp0"
echo ========================================================
echo   BioLab Connect｜啟動本機網站預覽 (http://127.0.0.1:5000)
echo ========================================================

set PY_EXE=python
if exist ".venv\Scripts\python.exe" set PY_EXE=.venv\Scripts\python.exe

start "" "http://127.0.0.1:5000"
"%PY_EXE%" -m web.app
pause
