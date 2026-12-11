"""
SQLite 資料庫存取輔助層空殼 (web/db.py)
對應任務卡：TASKS.md -> 1-2
"""

from __future__ import annotations

import json
import os
import sqlite3
from pathlib import Path
from typing import Any

ROOT_DIR = Path(__file__).resolve().parent.parent


def get_db_path() -> Path:
    rel = os.getenv("SQLITE_DB_PATH", "instance/biolab.db")
    return ROOT_DIR / rel


def list_recent_runs(limit: int = 10) -> list[dict[str, Any]]:
    db_path = get_db_path()
    if not db_path.exists():
        return []
    conn = sqlite3.connect(db_path)
    conn.row_factory = sqlite3.Row
    try:
        cur = conn.execute(
            "SELECT run_id, exp_id, course_name, group_id, method_version, conditions_json, is_synthetic_demo "
            "FROM runs ORDER BY rowid DESC LIMIT ?",
            (limit,),
        )
        items = []
        for r in cur.fetchall():
            d = dict(r)
            d["conditions"] = json.loads(d.pop("conditions_json", "{}"))
            items.append(d)
        return items
    except sqlite3.Error:
        return []
    finally:
        conn.close()
