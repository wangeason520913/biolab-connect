"""
通用資料匯入模組空殼 (core/ingest/parser.py)
對應任務卡：TASKS.md -> 1-2
"""

from __future__ import annotations

import csv
from pathlib import Path

from contracts.schemas import ObservationRow

REQUIRED_COLUMNS = {
    "run_id",
    "group_id",
    "sample_id",
    "sample_role",
    "biological_repeat_id",
    "technical_repeat_id",
    "value",
    "unit",
}


def load_observations_from_csv(csv_path: Path) -> list[ObservationRow]:
    """
    讀取標準 CSV 並轉換為 ObservationRow 清單。
    TODO(任務 1-2): 擴充支援 Excel (.xlsx)、欄位映射防呆與友善錯誤回報。
    """
    rows: list[ObservationRow] = []
    with csv_path.open("r", encoding="utf-8-sig") as f:
        reader = csv.DictReader(f)
        fieldnames = set(reader.fieldnames or [])
        missing = REQUIRED_COLUMNS - fieldnames
        if missing:
            raise ValueError(f"缺少必備資料欄位：{sorted(missing)}")

        for r in reader:
            known_conc = float(r["known_conc"]) if r.get("known_conc") not in (None, "") else None
            dil = float(r["dilution_factor"]) if r.get("dilution_factor") not in (None, "") else None
            rows.append(
                ObservationRow(
                    run_id=r["run_id"],
                    group_id=r["group_id"],
                    sample_id=r["sample_id"],
                    sample_role=r["sample_role"],  # type: ignore[arg-type]
                    biological_repeat_id=r["biological_repeat_id"],
                    technical_repeat_id=r["technical_repeat_id"],
                    value=float(r["value"]),
                    unit=r["unit"],
                    known_conc=known_conc,
                    dilution_factor=dil,
                    well_pos=r.get("well_pos") or None,
                )
            )
    return rows
