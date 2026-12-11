# GitHub Copilot Instructions for BioLab Connect (VS Code)

開發任何功能或執行 Git 操作前，請**務必先完整讀取專案根目錄的 `AGENTS.md`、`TASKS.md` 與 `contracts/schemas.py`**，並嚴格遵守其中的所有規範：

1. **零衝突邊界**：只修改使用者在 `TASKS.md` 認領之任務卡所指定的「獨佔修改路徑」，**嚴禁修改 `contracts/schemas.py`、`contracts/base_experiment.py` 或其他隊友負責的資料夾**。
2. **技術棧與科學紅線**：完全遵照 `AGENTS.md` 第 2、3 節（Flask + SQLite + pandas/SciPy + Plotly.js + tkinter；不自動刪除異常點、區分 `biological_repeat_id` 與 `technical_repeat_id`、配液共用 `core/prep/calculator.py`）。
3. **代管 Git 三口訣**：當使用者輸入 **「開工同步」**、**「自我測試」** 或 **「收工上傳」** 時，請嚴格依照 `AGENTS.md` 第 5 節步驟執行 Windows PowerShell 指令。
4. **期末必交 AI 對話紀錄**：在「收工上傳」時，除了更新 `vibe_logs/<學號_姓名>.md` 外，請主動提醒使用者在 VS Code 指令面板（`Ctrl+Shift+P`）執行 `Chat: Export Chat...`，將對話匯出成 `.json` 存入 `ai_chat_logs/<學號_姓名>/` 資料夾中一併推送！
