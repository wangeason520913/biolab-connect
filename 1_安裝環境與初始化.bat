@echo off
chcp 65001 >nul
cd /d "%~dp0"
echo ========================================================
echo   BioLab Connect｜一鍵建立虛擬環境、安裝套件與初始化資料庫
echo ========================================================

if not exist ".venv\Scripts\python.exe" (
    echo [1/4] 正在建立 Python 虛擬環境 .venv ...
    python -m venv .venv
)

echo [2/4] 正在安裝專案所需套件 (requirements.txt) ...
".venv\Scripts\python.exe" -m pip install --upgrade pip
".venv\Scripts\python.exe" -m pip install -r requirements.txt

if not exist ".env" (
    echo [3/4] 正在建立本機 .env 設定檔（可稍後貼入 GEMINI_API_KEY）...
    copy ".env.example" ".env" >nul
)

echo [4/4] 正在初始化本機 SQLite 示範資料庫與執行自我測試 ...
".venv\Scripts\python.exe" scripts\seed_db.py
".venv\Scripts\python.exe" -m pytest

echo.
echo [OK] 前置環境全部就緒！現在可以雙擊「2_啟動網站預覽.bat」查看網站。
pause
