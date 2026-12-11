@echo off
chcp 65001 >nul
cd /d "%~dp0"
echo ========================================================
echo   BioLab Connect｜匯出我的 Antigravity AI 對話紀錄
echo ========================================================

set PY_EXE=python
if exist ".venv\Scripts\python.exe" set PY_EXE=.venv\Scripts\python.exe

"%PY_EXE%" tools\export_ai_chats.py
echo.
pause
