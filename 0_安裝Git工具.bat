@echo off
chcp 65001 >nul
echo ========================================================
echo   BioLab Connect｜一鍵安裝 GitHub Desktop 與 Git 工具 (免管理員權限)
echo ========================================================
where git >nul 2>nul
if %ERRORLEVEL% EQU 0 (
    echo [OK] 你的電腦已經可以使用 Git 指令了！版本如下：
    git --version
    pause
    exit /b 0
)

echo 正在透過 Windows 內建 winget 安裝官方 GitHub Desktop (內含完整 Git)...
winget install --id GitHub.GitHubDesktop -e --source winget --accept-package-agreements --accept-source-agreements

powershell -NoProfile -Command "$gitCmd = Get-ChildItem -Path \"$env:LOCALAPPDATA\GitHubDesktop\" -Filter git.exe -Recurse -ErrorAction SilentlyContinue | Where-Object { $_.FullName -like '*\git\cmd\git.exe' } | Select-Object -First 1; if ($gitCmd) { $dir = $gitCmd.DirectoryName; $uPath = [Environment]::GetEnvironmentVariable('Path', 'User'); if ($uPath -notlike \"*$dir*\") { [Environment]::SetEnvironmentVariable('Path', \"$uPath;$dir\", 'User'); Write-Host \"[OK] 已自動將 Git 加入使用者環境變數 PATH: $dir\" } }"

echo.
echo [完成] 請「關閉並重新開啟」Antigravity 或 VS Code，並在 GitHub Desktop 登入你的 GitHub 帳號！
pause
