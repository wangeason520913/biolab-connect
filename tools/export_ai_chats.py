"""
全組 AI 對話紀錄自動收集與期末打包工具 (tools/export_ai_chats.py)

滿足期末繳交規定：
1. 整合全組成員的 AI 對話記錄
2. 轉為純文字格式 (.md 與 .json)
3. 明確標註每一份是哪位組員進行的對話
4. 一鍵壓縮成單一壓縮檔 (`dist/第9組_AI對話記錄.zip`)
"""

from __future__ import annotations

import argparse
import json
import os
import re
import zipfile
from datetime import datetime
from pathlib import Path
from urllib.parse import unquote

ROOT_DIR = Path(__file__).resolve().parent.parent
LOGS_ROOT = ROOT_DIR / "ai_chat_logs"
MEMBER_ID_FILE = ROOT_DIR / ".member_id"
DIST_DIR = ROOT_DIR / "dist"

MEMBERS = [
    "B14B02035_廖柏賢",
    "B14B02021_陳元安",
    "B14B02020_王奕翔",
    "B14B02014_王孝謙",
    "B14502113_許魯祥",
]

PROJECT_KEYWORDS = (
    "biolab",
    "bradford",
    "期末前置作業討論",
    "生化實驗學習平台",
    "七頁籤",
    "可比較性",
    str(ROOT_DIR.name).lower(),
)

USER_REQ_RE = re.compile(r"<USER_REQUEST>\s*(.*?)\s*</USER_REQUEST>", re.DOTALL)


def extract_clean_user_text(raw: str) -> str:
    match = USER_REQ_RE.search(raw)
    if match:
        return match.group(1).strip()
    return raw.strip()


def resolve_member(cli_member: str | None) -> str:
    if cli_member:
        MEMBER_ID_FILE.write_text(cli_member.strip(), encoding="utf-8")
        return cli_member.strip()

    if MEMBER_ID_FILE.exists():
        saved = MEMBER_ID_FILE.read_text(encoding="utf-8").strip()
        if saved:
            return saved

    print("\n=== 請選擇你是哪一位組員（只需選一次，本機會自動記住）===")
    for idx, m in enumerate(MEMBERS, start=1):
        print(f"  [{idx}] {m}")
    choice = input("請輸入編號 (1-5)：").strip()
    try:
        selected = MEMBERS[int(choice) - 1]
    except Exception:
        selected = choice if choice else MEMBERS[0]
    MEMBER_ID_FILE.write_text(selected, encoding="utf-8")
    return selected


def is_project_related_transcript(transcript_path: Path) -> bool:
    """檢查 Antigravity transcript 是否屬於本專案（避免匯出組員無關的私人對話）。"""
    try:
        sample_text = unquote(transcript_path.read_text(encoding="utf-8", errors="ignore")).lower()
    except OSError:
        return False
    return any(k.lower() in sample_text for k in PROJECT_KEYWORDS)


def export_antigravity_chats(member: str) -> int:
    brain_dir = Path(os.path.expanduser("~")) / ".gemini" / "antigravity" / "brain"
    target_dir = LOGS_ROOT / member
    target_dir.mkdir(parents=True, exist_ok=True)

    if not brain_dir.exists():
        print(f"[提示] 未偵測到 Antigravity 對話目錄 ({brain_dir})。若你使用 VS Code Copilot，請用 `Chat: Export Chat...` 匯出至 {target_dir}")
        return 0

    exported_count = 0
    for conv_dir in sorted(brain_dir.iterdir()):
        if not conv_dir.is_dir():
            continue
        logs_dir = conv_dir / ".system_generated" / "logs"
        transcript_file = logs_dir / "transcript_full.jsonl"
        if not transcript_file.exists():
            transcript_file = logs_dir / "transcript.jsonl"
        if not transcript_file.exists():
            continue
        if not is_project_related_transcript(transcript_file):
            continue

        turns: list[dict[str, str]] = []
        started_at = ""
        with transcript_file.open("r", encoding="utf-8", errors="ignore") as f:
            for line in f:
                line = line.strip()
                if not line:
                    continue
                try:
                    entry = json.loads(line)
                except json.JSONDecodeError:
                    continue

                created = entry.get("created_at", "")
                if not started_at and created:
                    started_at = created

                src = entry.get("source")
                etype = entry.get("type")
                content = entry.get("content", "")

                if src == "USER_EXPLICIT" and etype == "USER_INPUT" and content:
                    turns.append(
                        {
                            "role": "組員提示詞 (User)",
                            "timestamp": created,
                            "text": extract_clean_user_text(content),
                        }
                    )
                elif src == "MODEL" and etype == "PLANNER_RESPONSE" and content:
                    turns.append(
                        {
                            "role": "AI 助理回覆 (Antigravity)",
                            "timestamp": created,
                            "text": content.strip(),
                        }
                    )

        if not turns:
            continue

        short_id = conv_dir.name[:8]
        md_path = target_dir / f"{member}_antigravity_{short_id}.md"
        json_path = target_dir / f"{member}_antigravity_{short_id}.json"

        md_lines = [
            f"# BioLab Connect 開發過程 AI 對話記錄",
            f"- **進行對話組員**：{member}",
            f"- **開發工具**：Google Antigravity IDE",
            f"- **對話編號**：`{conv_dir.name}`",
            f"- **起始時間**：{started_at}",
            f"- **匯出時間**：{datetime.now().isoformat(timespec='seconds')}",
            "",
            "---",
            "",
        ]
        for idx, t in enumerate(turns, start=1):
            md_lines.append(f"## 訊息 {idx}｜{t['role']} ({t['timestamp']})")
            md_lines.append("")
            md_lines.append(t["text"])
            md_lines.append("")

        md_path.write_text("\n".join(md_lines), encoding="utf-8")
        json_path.write_text(
            json.dumps(
                {
                    "group": "第 9 組 - BioLab Connect",
                    "member": member,
                    "tool": "Antigravity",
                    "conversation_id": conv_dir.name,
                    "started_at": started_at,
                    "turns": turns,
                },
                ensure_ascii=False,
                indent=2,
            ),
            encoding="utf-8",
        )
        exported_count += 1

    print(f"[OK] 已為組員【{member}】匯出 {exported_count} 份專案 AI 對話紀錄至：{target_dir}")
    return exported_count


def package_all_logs_zip() -> Path:
    DIST_DIR.mkdir(parents=True, exist_ok=True)
    zip_path = DIST_DIR / "第9組_AI對話記錄.zip"

    summary_lines = [
        "# 第 9 組（BioLab Connect）程式開發過程 AI 對話記錄總索引",
        f"- 打包時間：{datetime.now().isoformat(timespec='seconds')}",
        "- 格式說明：依課程規定整合全組組員對話紀錄（純文字 `.md` / `.json` / `.txt`），並按「學號_姓名」分資料夾與檔名標註。",
        "",
        "## 各組員收錄檔案清單",
    ]

    collected_files: list[Path] = []
    for m in MEMBERS:
        m_dir = LOGS_ROOT / m
        m_dir.mkdir(parents=True, exist_ok=True)
        files = sorted(
            f for f in m_dir.iterdir()
            if f.is_file() and f.suffix.lower() in {".md", ".json", ".txt"} and f.name != "README.md"
        )
        summary_lines.append(f"### {m}（共 {len(files)} 份檔案）")
        if files:
            for f in files:
                summary_lines.append(f"- `{m}/{f.name}`")
                collected_files.append(f)
        else:
            summary_lines.append("- *(尚無匯出檔案，請確認該組員已執行匯出並推送至 GitHub)*")
        summary_lines.append("")

    index_file = LOGS_ROOT / "00_全組AI對話記錄總索引.md"
    index_file.write_text("\n".join(summary_lines), encoding="utf-8")

    with zipfile.ZipFile(zip_path, "w", zipfile.ZIP_DEFLATED) as zf:
        zf.write(index_file, arcname=index_file.name)
        for f in collected_files:
            rel = f.relative_to(LOGS_ROOT)
            zf.write(f, arcname=str(rel))

    print(f"[OK] 全組 AI 對話紀錄壓縮檔已產生：{zip_path}（共收錄 {len(collected_files)} 份紀錄檔）")
    return zip_path


def main() -> None:
    parser = argparse.ArgumentParser(description="匯出或打包 BioLab Connect AI 對話紀錄")
    parser.add_argument("--member", type=str, default=None, help="指定組員學號_姓名（如 B14B02020_王奕翔）")
    parser.add_argument("--zip", action="store_true", help="將全組 ai_chat_logs/ 打包成期末繳交用 zip")
    args = parser.parse_args()

    if args.zip:
        package_all_logs_zip()
        return

    member = resolve_member(args.member)
    export_antigravity_chats(member)


if __name__ == "__main__":
    main()
