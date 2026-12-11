@echo off
chcp 65001 >nul
cd /d "%~dp0"
echo ========================================================
echo   BioLab Connect｜期末一鍵打包全組 AI 對話紀錄 (.zip)
echo ========================================================

set PY_EXE=python
if exist ".venv\Scripts\python.exe" set PY_EXE=.venv\Scripts\python.exe

"%PY_EXE%" tools\export_ai_chats.py --zip
echo.
pause
