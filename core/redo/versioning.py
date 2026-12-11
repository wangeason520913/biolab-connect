"""
保存與重做版本比對空殼 (core/redo/versioning.py)
對應任務卡：TASKS.md -> 1-2
"""

from __future__ import annotations

from typing import Any
from contracts.schemas import RunMetadata


def compare_redo_runs(prev_run: RunMetadata, new_run: RunMetadata) -> dict[str, Any]:
    """
    比較重做前後的實驗條件差異（多項條件同時改動時提醒不可歸因於單一因子）。
    TODO(任務 1-2): 完整實作前後數值改善幅度與更動因子檢核。
    """
    changed: list[str] = []
    all_keys = sorted(set(prev_run.conditions.keys()) | set(new_run.conditions.keys()))
    for k in all_keys:
        if prev_run.conditions.get(k) != new_run.conditions.get(k):
            changed.append(k)

    multi_factor_warning = (
        "注意：本次同時更動多項條件，不可直接將結果差異歸因於單一因素。"
        if len(changed) > 1
        else None
    )
    return {
        "parent_run_id": prev_run.run_id,
        "new_run_id": new_run.run_id,
        "changed_factors": changed,
        "multi_factor_warning": multi_factor_warning,
    }
