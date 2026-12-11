"""
權威教材與公開參考來源爬蟲空殼 (tools/crawler/fetch_references.py)
對應任務卡：TASKS.md -> 4-2
"""

from __future__ import annotations

import json
from datetime import datetime
from pathlib import Path

import requests
from bs4 import BeautifulSoup

ROOT_DIR = Path(__file__).resolve().parents[2]
OUTPUT_FILE = ROOT_DIR / "fixtures" / "reference_cards.json"


def fetch_page_title(url: str) -> str:
    """抓取核准公開教材頁面的標題（TODO(任務 4-2): 補齊計劃書第 19 節 12 筆來源與錯誤處理）。"""
    resp = requests.get(url, timeout=10)
    resp.raise_for_status()
    soup = BeautifulSoup(resp.text, "html.parser")
    return soup.title.string.strip() if soup.title and soup.title.string else url


if __name__ == "__main__":
    print(f"[{datetime.now().isoformat(timespec='seconds')}] 證據卡預設檔案位置：{OUTPUT_FILE}")
    if OUTPUT_FILE.exists():
        cards = json.loads(OUTPUT_FILE.read_text(encoding="utf-8"))
        print(f"目前已載入 {len(cards)} 張核准參考文獻證據卡。")
