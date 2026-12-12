"""SQLite Run 儲存；沿用 seed 資料表並保留不可變的分析快照。"""

from __future__ import annotations

import json
import hashlib
import math
import os
import sqlite3
import uuid
from collections import Counter
from copy import deepcopy
from dataclasses import dataclass, replace
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from contracts.schemas import AnalysisSummary, ObservationRow, QualityFlag, RunMetadata, ThreeSentences
from core.ingest.parser import MAX_FILE_BYTES
from core.redo.versioning import compare_redo_runs, observation_fingerprint

ROOT_DIR = Path(__file__).resolve().parent.parent


@dataclass
class SourceFile:
    filename: str
    content: bytes


@dataclass
class StoredRun:
    metadata: RunMetadata
    observations: list[ObservationRow]
    summary: AnalysisSummary | None
    source_file: SourceFile | None = None


def get_db_path() -> Path:
    return ROOT_DIR / os.getenv("SQLITE_DB_PATH", "instance/biolab.db")


def _connect() -> sqlite3.Connection:
    path = get_db_path().resolve()
    if not path.is_file():
        raise sqlite3.OperationalError(f"資料庫不存在：{path}；請先初始化示範資料庫。")
    conn = sqlite3.connect(path.as_uri() + "?mode=rw", uri=True)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    return conn


def _json(value: Any) -> str:
    return json.dumps(value, ensure_ascii=False, allow_nan=False)


def _ensure_auxiliary_tables(conn: sqlite3.Connection) -> None:
    conn.execute(
        "CREATE TABLE IF NOT EXISTS observation_extensions ("
        "observation_id INTEGER PRIMARY KEY REFERENCES observations(id), "
        "time_min REAL, lane_id TEXT)"
    )
    conn.execute(
        "CREATE TABLE IF NOT EXISTS run_analysis_snapshots ("
        "run_id TEXT PRIMARY KEY REFERENCES runs(run_id), summary_json TEXT NOT NULL)"
    )
    conn.execute(
        "CREATE TABLE IF NOT EXISTS run_source_files ("
        "run_id TEXT PRIMARY KEY REFERENCES runs(run_id), filename TEXT NOT NULL, content BLOB NOT NULL)"
    )
    conn.execute(
        "CREATE TABLE IF NOT EXISTS run_save_requests ("
        "request_key TEXT PRIMARY KEY, fingerprint TEXT NOT NULL, run_id TEXT NOT NULL REFERENCES runs(run_id))"
    )


def _metadata(row: sqlite3.Row) -> RunMetadata:
    return RunMetadata(
        run_id=row["run_id"], exp_id=row["exp_id"], course_name=row["course_name"],
        group_id=row["group_id"], method_version=row["method_version"],
        conditions=json.loads(row["conditions_json"]),
        operation_events=json.loads(row["operation_events_json"]),
        parent_run_id=row["parent_run_id"], changed_factors=json.loads(row["changed_factors_json"]),
        is_synthetic_demo=bool(row["is_synthetic_demo"]), created_at=row["created_at"],
    )


def _summary(data: str) -> AnalysisSummary:
    payload = json.loads(data)
    payload["quality_flags"] = [QualityFlag(**flag) for flag in payload["quality_flags"]]
    payload["three_sentences"] = ThreeSentences(**payload["three_sentences"])
    return AnalysisSummary(**payload)


def save_run(
    metadata: RunMetadata,
    observations: list[ObservationRow],
    summary: AnalysisSummary,
    *,
    new_run_id: str | None = None,
    source_file: SourceFile | None = None,
    idempotency_key: str | None = None,
) -> RunMetadata:
    """建立不可覆寫的正式版本，回傳新 metadata；不修改傳入物件。

    observations 和 summary 必須屬於來源 metadata.run_id。
    預設以 UUID 建立正式 ID；指定 new_run_id 時仍禁止 DEMO 前綴及重複。
    預設將相同輸入視為同一次保存重試；可提供穩定的 idempotency_key。
    同一 key 不可用於不同內容；刻意建立相同內容的新版本需使用不同的 key。
    """
    if not metadata.run_id.strip() or not metadata.group_id.strip() or not metadata.exp_id.strip():
        raise ValueError("來源 Run、組別及實驗識別碼不可空白。")
    if metadata.parent_run_id is not None and (
        not metadata.parent_run_id.strip() or metadata.parent_run_id != metadata.parent_run_id.strip()
    ):
        raise ValueError("父版本識別碼不可空白。")
    if not observations:
        raise ValueError("至少需要一筆觀測資料。")
    if source_file is not None:
        if not isinstance(source_file.content, bytes) or len(source_file.content) > MAX_FILE_BYTES:
            raise ValueError("原始檔案必須為不超過匯入大小上限的位元組資料。")
        if not source_file.filename.strip() or len(source_file.filename) > 255:
            raise ValueError("原始檔案名稱不可空白或超過 255 字元。")
    if any(row.run_id != metadata.run_id or row.group_id != metadata.group_id for row in observations):
        raise ValueError("觀測資料的 Run 或組別與來源版本不一致。")
    if any(
        value is not None and not math.isfinite(value)
        for row in observations
        for value in (row.value, row.known_conc, row.dilution_factor, row.time_min)
    ):
        raise ValueError("觀測數值必須是有效的有限數值。")
    if (summary.run_id, summary.exp_id, summary.method_version) != (
        metadata.run_id, metadata.exp_id, metadata.method_version
    ):
        raise ValueError("分析摘要與來源版本不一致。")
    if metadata.run_id.upper().startswith("DEMO") and not metadata.is_synthetic_demo:
        raise ValueError("示範資料來源必須保留合成資料標記。")
    if idempotency_key is not None and (not idempotency_key.strip() or len(idempotency_key) > 200):
        raise ValueError("保存請求識別碼不可空白或超過 200 字元。")
    fingerprint = None
    request_key = None
    if new_run_id is None or idempotency_key is not None:
        payload = {
            "metadata": metadata.to_dict(), "observations": [row.to_dict() for row in observations],
            "summary": summary.to_dict(), "new_run_id": new_run_id,
            "source": None if source_file is None else {
                "filename": source_file.filename,
                "sha256": hashlib.sha256(source_file.content).hexdigest(),
            },
        }
        fingerprint = hashlib.sha256(json.dumps(
            payload, sort_keys=True, ensure_ascii=False, allow_nan=False
        ).encode("utf-8")).hexdigest()
        request_key = "key:" + idempotency_key if idempotency_key is not None else "auto:" + fingerprint
    saved_id = new_run_id if new_run_id is not None else f"RUN-{uuid.uuid4().hex}"
    if (not saved_id.strip() or saved_id != saved_id.strip()
            or saved_id.upper().startswith("DEMO") or saved_id == metadata.run_id):
        raise ValueError("正式 Run ID 不可空白、與來源相同或使用 DEMO 前綴。")
    saved = replace(
        metadata, run_id=saved_id,
        created_at=datetime.now(timezone.utc).isoformat(),
    )
    saved_summary = replace(summary, run_id=saved_id)

    conn = _connect()
    try:
        with conn:
            conn.execute("BEGIN IMMEDIATE")
            _ensure_auxiliary_tables(conn)
            if request_key:
                existing = conn.execute(
                    "SELECT fingerprint, run_id FROM run_save_requests WHERE request_key = ?", (request_key,)
                ).fetchone()
                if existing:
                    if existing["fingerprint"] != fingerprint:
                        raise ValueError("保存請求識別碼已用於不同內容。")
                    return _metadata(conn.execute(
                        "SELECT * FROM runs WHERE run_id = ?", (existing["run_id"],)
                    ).fetchone())
            source_run = conn.execute("SELECT run_id FROM runs WHERE run_id = ?", (metadata.run_id,)).fetchone()
            if (source_run is not None and not metadata.run_id.upper().startswith("DEMO")
                    and metadata.parent_run_id != metadata.run_id):
                raise ValueError("從既有分析建立新版本時，父版本必須指向來源 Run。")
            if saved.parent_run_id:
                parent = conn.execute(
                    "SELECT exp_id, is_synthetic_demo FROM runs WHERE run_id = ?", (saved.parent_run_id,)
                ).fetchone()
                if parent is None:
                    raise ValueError("找不到父版本。")
                if parent["exp_id"] != saved.exp_id:
                    raise ValueError("父版本與新版本的實驗不一致。")
                if parent["is_synthetic_demo"] and not saved.is_synthetic_demo:
                    raise ValueError("從合成示範建立的版本必須保留合成資料標記。")
                parent_run = get_run(saved.parent_run_id)
                if parent_run is None:
                    raise ValueError("找不到父版本。")
                old_counts = Counter(observation_fingerprint(row) for row in parent_run.observations)
                new_counts = Counter(observation_fingerprint(row) for row in observations)
                removed = old_counts - new_counts
                old_events = Counter(
                    e.get("row_fingerprint") for e in parent_run.metadata.operation_events
                    if e.get("type") == "observation_exclusion" and e.get("note", "").strip()
                )
                new_events = Counter(
                    e.get("row_fingerprint") for e in saved.operation_events
                    if e.get("type") == "observation_exclusion" and e.get("note", "").strip()
                )
                if removed - (new_events - old_events):
                    raise ValueError("移除或修改原始觀測時，必須逐筆記錄來源識別及排除原因。")
                comparison = compare_redo_runs(parent_run.metadata, saved)
                factors = list(saved.changed_factors)
                for factor in comparison["changed_factors"]:
                    if factor not in factors:
                        factors.append(factor)
                if parent_run.metadata.method_version != saved.method_version and "method_version" not in factors:
                    factors.append("method_version")
                if old_counts != new_counts and "observations" not in factors:
                    factors.append("observations")
                saved = replace(saved, changed_factors=factors)
                if source_file is None:
                    source_file = parent_run.source_file
            conn.execute(
                "INSERT INTO runs (run_id, exp_id, course_name, group_id, method_version, "
                "conditions_json, operation_events_json, parent_run_id, changed_factors_json, "
                "is_synthetic_demo, created_at) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
                (saved.run_id, saved.exp_id, saved.course_name, saved.group_id, saved.method_version,
                 _json(saved.conditions), _json(saved.operation_events), saved.parent_run_id,
                 _json(saved.changed_factors), int(saved.is_synthetic_demo), saved.created_at),
            )
            for row in observations:
                cursor = conn.execute(
                    "INSERT INTO observations (run_id, group_id, sample_id, sample_role, "
                    "biological_repeat_id, technical_repeat_id, known_conc, dilution_factor, "
                    "value, unit, well_pos, extra_json) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
                    (saved_id, row.group_id, row.sample_id, row.sample_role, row.biological_repeat_id,
                     row.technical_repeat_id, row.known_conc, row.dilution_factor, row.value,
                     row.unit, row.well_pos, _json(row.extra)),
                )
                conn.execute(
                    "INSERT INTO observation_extensions (observation_id, time_min, lane_id) VALUES (?, ?, ?)",
                    (cursor.lastrowid, row.time_min, row.lane_id),
                )
            conn.execute(
                "INSERT INTO run_analysis_snapshots (run_id, summary_json) VALUES (?, ?)",
                (saved_id, _json(saved_summary.to_dict())),
            )
            if source_file is not None:
                conn.execute(
                    "INSERT INTO run_source_files (run_id, filename, content) VALUES (?, ?, ?)",
                    (saved_id, source_file.filename, source_file.content),
                )
            if request_key:
                conn.execute(
                    "INSERT INTO run_save_requests (request_key, fingerprint, run_id) VALUES (?, ?, ?)",
                    (request_key, fingerprint, saved_id),
                )
    finally:
        conn.close()
    return saved


def get_run(run_id: str) -> StoredRun | None:
    conn = _connect()
    try:
        row = conn.execute("SELECT * FROM runs WHERE run_id = ?", (run_id,)).fetchone()
        if row is None:
            return None
        tables = {r["name"] for r in conn.execute(
            "SELECT name FROM sqlite_master WHERE type = 'table' "
            "AND name IN ('observation_extensions', 'run_analysis_snapshots', 'run_source_files')"
        )}
        if "observation_extensions" in tables:
            sql = ("SELECT o.*, e.time_min, e.lane_id FROM observations o "
                   "LEFT JOIN observation_extensions e ON e.observation_id = o.id "
                   "WHERE o.run_id = ? ORDER BY o.id")
        else:
            sql = "SELECT o.*, NULL AS time_min, NULL AS lane_id FROM observations o WHERE o.run_id = ? ORDER BY o.id"
        rows = [
            ObservationRow(
                run_id=r["run_id"], group_id=r["group_id"], sample_id=r["sample_id"],
                sample_role=r["sample_role"], biological_repeat_id=r["biological_repeat_id"],
                technical_repeat_id=r["technical_repeat_id"], value=r["value"], unit=r["unit"],
                known_conc=r["known_conc"], dilution_factor=r["dilution_factor"], well_pos=r["well_pos"],
                time_min=r["time_min"], lane_id=r["lane_id"], extra=json.loads(r["extra_json"]),
            )
            for r in conn.execute(sql, (run_id,))
        ]
        snapshot = None
        if "run_analysis_snapshots" in tables:
            snapshot = conn.execute(
                "SELECT summary_json FROM run_analysis_snapshots WHERE run_id = ?", (run_id,)
            ).fetchone()
        source = None
        if "run_source_files" in tables:
            source = conn.execute(
                "SELECT filename, content FROM run_source_files WHERE run_id = ?", (run_id,)
            ).fetchone()
        return StoredRun(
            _metadata(row), rows, _summary(snapshot["summary_json"]) if snapshot else None,
            SourceFile(source["filename"], source["content"]) if source else None,
        )
    finally:
        conn.close()


def list_recent_runs(limit: int = 10) -> list[dict[str, Any]]:
    if not get_db_path().exists():
        return []
    conn = _connect()
    try:
        rows = conn.execute(
            "SELECT run_id, exp_id, course_name, group_id, method_version, conditions_json, is_synthetic_demo "
            "FROM runs ORDER BY rowid DESC LIMIT ?", (limit,),
        )
        items = []
        for row in rows:
            item = dict(row)
            item["conditions"] = json.loads(item.pop("conditions_json"))
            items.append(item)
        return items
    finally:
        conn.close()


def list_runs_for_experiment(exp_id: str, limit: int = 100) -> list[RunMetadata]:
    conn = _connect()
    try:
        return [_metadata(row) for row in conn.execute(
            "SELECT * FROM runs WHERE exp_id = ? ORDER BY rowid DESC LIMIT ?", (exp_id, limit)
        )]
    finally:
        conn.close()


def list_child_runs(run_id: str) -> list[RunMetadata]:
    conn = _connect()
    try:
        return [_metadata(row) for row in conn.execute(
            "SELECT * FROM runs WHERE parent_run_id = ? ORDER BY rowid", (run_id,)
        )]
    finally:
        conn.close()


def get_parent_run(run_id: str) -> StoredRun | None:
    run = get_run(run_id)
    if run is None or run.metadata.parent_run_id is None:
        return None
    return get_run(run.metadata.parent_run_id)


def create_redo_draft(run_id: str, reason: str) -> StoredRun:
    """建立獨立的未保存草稿；不重新分析或修改父版本。"""
    if not reason.strip():
        raise ValueError("請填寫重做原因。")
    parent = get_run(run_id)
    if parent is None:
        raise ValueError("找不到父版本。")
    draft_id = f"DRAFT-{uuid.uuid4().hex}"
    metadata = deepcopy(parent.metadata)
    metadata.run_id = draft_id
    metadata.parent_run_id = run_id
    metadata.changed_factors = []
    metadata.created_at = ""
    metadata.operation_events.append({
        "type": "redo_change_reason", "note": reason,
        "time": datetime.now(timezone.utc).isoformat(),
    })
    rows = [replace(deepcopy(row), run_id=draft_id) for row in parent.observations]
    return StoredRun(metadata, rows, None, deepcopy(parent.source_file))


def exclude_draft_observation(draft: StoredRun, index: int, reason: str) -> StoredRun:
    """明確排除一列並保留可追溯指紋與原因；不修改輸入草稿。"""
    if not draft.metadata.parent_run_id or not draft.metadata.run_id.startswith("DRAFT-"):
        raise ValueError("僅可在重做草稿中記錄排除。")
    if not reason.strip():
        raise ValueError("請填寫排除原因。")
    if index < 0 or index >= len(draft.observations):
        raise IndexError("找不到指定的觀測列。")
    result = deepcopy(draft)
    row = result.observations.pop(index)
    result.metadata.operation_events.append({
        "type": "observation_exclusion", "row_fingerprint": observation_fingerprint(row),
        "sample_id": row.sample_id, "note": reason,
        "time": datetime.now(timezone.utc).isoformat(),
    })
    result.summary = None
    return result
