"""
跨組「四態可比較性檢查」通用引擎空殼 (core/comparability/engine.py)
對應任務卡：TASKS.md -> 2-1
"""

from __future__ import annotations

from contracts.schemas import ComparabilityResult, RunMetadata


def check_comparability(
    run_a: RunMetadata,
    run_b: RunMetadata,
    comparability_keys: dict[str, list[str]],
) -> ComparabilityResult:
    """
    根據兩筆 Run 的實驗種類與關鍵條件，回傳四種可比狀態之一。
    TODO(任務 2-1): 擴充完整欄位差異明細、去識別化摘要與各實驗細部比較規則。
    """
    if run_a.exp_id != run_b.exp_id or run_a.method_version != run_b.method_version:
        return ComparabilityResult(
            state="incomparable",
            state_label="不適合比較",
            allow_merge_fit=False,
            reason_summary=f"方法不同（{run_a.method_version} vs {run_b.method_version}），系統強制阻擋合併擬合。",
            diff_fields=[
                {
                    "field": "method_version",
                    "run_a": run_a.method_version,
                    "run_b": run_b.method_version,
                }
            ],
        )

    for req in comparability_keys.get("required_info", []):
        if run_a.conditions.get(req) in (None, "") or run_b.conditions.get(req) in (None, ""):
            return ComparabilityResult(
                state="insufficient_info",
                state_label="資訊不足",
                allow_merge_fit=False,
                reason_summary=f"缺少關鍵條件欄位 `{req}`，請補填後再進行跨組比較。",
            )

    diffs = []
    for key in comparability_keys.get("stratify_if_diff", []):
        val_a = run_a.conditions.get(key)
        val_b = run_b.conditions.get(key)
        if val_a != val_b:
            diffs.append({"field": key, "run_a": val_a, "run_b": val_b})

    if diffs:
        return ComparabilityResult(
            state="stratified",
            state_label="需分層比較",
            allow_merge_fit=False,
            reason_summary="同方法但標準品、波長或批次不同，應分層呈現，不可直接合併成同一條校正線。",
            diff_fields=diffs,
        )

    return ComparabilityResult(
        state="comparable",
        state_label="可直接比較",
        allow_merge_fit=True,
        reason_summary="方法、波長與關鍵標準條件一致，允許並排疊圖比較。",
    )
