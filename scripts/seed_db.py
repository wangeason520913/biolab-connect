"""
本機示範 SQLite 資料庫初始化腳本 (scripts/seed_db.py)

因為 *.db 已加入 .gitignore 避免 4 台電腦二進位衝突，
每台電腦在「1_安裝環境與初始化.bat」或「開工同步」時執行此腳本，
即可由 fixtures/ 一鍵生成結構與示範案例完全一致的 instance/biolab.db。
"""

from __future__ import annotations

import csv
import json
import os
import sqlite3
from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parent.parent
DEFAULT_DB_PATH = ROOT_DIR / os.getenv("SQLITE_DB_PATH", "instance/biolab.db")
FIXTURES_DIR = ROOT_DIR / "fixtures"


SCHEMA_SQL = """
CREATE TABLE IF NOT EXISTS runs (
    run_id TEXT PRIMARY KEY,
    exp_id TEXT NOT NULL,
    course_name TEXT NOT NULL,
    group_id TEXT NOT NULL,
    method_version TEXT NOT NULL,
    conditions_json TEXT NOT NULL,
    operation_events_json TEXT NOT NULL,
    parent_run_id TEXT,
    changed_factors_json TEXT NOT NULL,
    is_synthetic_demo INTEGER NOT NULL DEFAULT 0,
    created_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS observations (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    run_id TEXT NOT NULL,
    group_id TEXT NOT NULL,
    sample_id TEXT NOT NULL,
    sample_role TEXT NOT NULL,
    biological_repeat_id TEXT NOT NULL,
    technical_repeat_id TEXT NOT NULL,
    known_conc REAL,
    dilution_factor REAL,
    value REAL NOT NULL,
    unit TEXT NOT NULL,
    well_pos TEXT,
    extra_json TEXT NOT NULL DEFAULT '{}',
    FOREIGN KEY (run_id) REFERENCES runs(run_id)
);
"""


def _parse_float(val: str | None) -> float | None:
    if val is None or str(val).strip() == "":
        return None
    return float(val)


def seed_database(db_path: Path = DEFAULT_DB_PATH) -> Path:
    db_path.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(db_path)
    try:
        conn.executescript(SCHEMA_SQL)

        # 載入跨組示範 Run 元資料
        cross_runs_file = FIXTURES_DIR / "cross_group_runs.json"
        if cross_runs_file.exists():
            runs_data = json.loads(cross_runs_file.read_text(encoding="utf-8"))
            for r in runs_data:
                conn.execute(
                    """
                    INSERT OR REPLACE INTO runs (
                        run_id, exp_id, course_name, group_id, method_version,
                        conditions_json, operation_events_json, parent_run_id,
                        changed_factors_json, is_synthetic_demo, created_at
                    ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                    """,
                    (
                        r["run_id"],
                        r["exp_id"],
                        r["course_name"],
                        r["group_id"],
                        r["method_version"],
                        json.dumps(r.get("conditions", {}), ensure_ascii=False),
                        json.dumps([], ensure_ascii=False),
                        None,
                        json.dumps([], ensure_ascii=False),
                        1 if r.get("is_synthetic_demo", True) else 0,
                        "2026-11-01T10:00:00",
                    ),
                )

        # 載入 04 節 Bradford 黃金合成數據集 (正常 / 異常點 / 漏填稀釋)
        demo_csvs = [
            ("DEMO-BRAD-01", "bradford_normal.csv", "04節標準合成示範"),
            ("DEMO-BRAD-OUTLIER", "bradford_outlier.csv", "04節含異常點示範"),
            ("DEMO-BRAD-NODIL", "bradford_missing_dilution.csv", "18節漏填稀釋倍數示範"),
        ]
        for run_id, filename, note in demo_csvs:
            csv_path = FIXTURES_DIR / filename
            if not csv_path.exists():
                continue
            conn.execute(
                """
                INSERT OR REPLACE INTO runs (
                    run_id, exp_id, course_name, group_id, method_version,
                    conditions_json, operation_events_json, parent_run_id,
                    changed_factors_json, is_synthetic_demo, created_at
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    run_id,
                    "exp01_bradford",
                    "生物化學實驗",
                    "Group_03",
                    "Bradford",
                    json.dumps(
                        {
                            "assay_method": "Bradford",
                            "wavelength_nm": 595,
                            "standard_protein": "BSA",
                            "reagent_batch": "LOT-2026A",
                            "reaction_time_min": 10,
                            "demo_label": note,
                        },
                        ensure_ascii=False,
                    ),
                    json.dumps([{"time": "10:05", "note": f"載入教學合成案例：{note}"}], ensure_ascii=False),
                    None,
                    json.dumps([], ensure_ascii=False),
                    1,
                    "2026-11-01T10:05:00",
                ),
            )
            conn.execute("DELETE FROM observations WHERE run_id = ?", (run_id,))
            with csv_path.open("r", encoding="utf-8") as f:
                reader = csv.DictReader(f)
                for row in reader:
                    conn.execute(
                        """
                        INSERT INTO observations (
                            run_id, group_id, sample_id, sample_role,
                            biological_repeat_id, technical_repeat_id,
                            known_conc, dilution_factor, value, unit, well_pos
                        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                        """,
                        (
                            row["run_id"],
                            row["group_id"],
                            row["sample_id"],
                            row["sample_role"],
                            row["biological_repeat_id"],
                            row["technical_repeat_id"],
                            _parse_float(row.get("known_conc")),
                            _parse_float(row.get("dilution_factor")),
                            float(row["value"]),
                            row["unit"],
                            row.get("well_pos"),
                        ),
                    )

        conn.commit()
    finally:
        conn.close()
    return db_path


if __name__ == "__main__":
    path = seed_database()
    print(f"[OK] 本機示範資料庫已初始化完成：{path}")
