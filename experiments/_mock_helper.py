"""供尚未實作之實驗卡帶 (exp02 ~ exp09) 產生符合契約的預覽空殼資料。"""

from __future__ import annotations

from contracts.schemas import AnalysisSummary, ObservationRow, RunMetadata, ThreeSentences


def build_placeholder_demo(exp_id: str, method_version: str) -> tuple[RunMetadata, list[ObservationRow]]:
    meta = RunMetadata(
        run_id=f"PREVIEW-{exp_id.upper()}",
        exp_id=exp_id,
        course_name="生物化學實驗",
        group_id="Preview_Group",
        method_version=method_version,
        conditions={"note": "前置空殼預覽模式"},
        is_synthetic_demo=True,
    )
    rows = [
        ObservationRow(
            run_id=meta.run_id,
            group_id=meta.group_id,
            sample_id="SAMPLE-1",
            sample_role="standard",
            biological_repeat_id="B1",
            technical_repeat_id="T1",
            value=0.25,
            unit="signal",
        ),
        ObservationRow(
            run_id=meta.run_id,
            group_id=meta.group_id,
            sample_id="SAMPLE-2",
            sample_role="unknown",
            biological_repeat_id="B2",
            technical_repeat_id="T1",
            value=0.52,
            unit="signal",
        ),
    ]
    return meta, rows


def build_placeholder_summary(exp_id: str, title: str, method_version: str, run_id: str) -> AnalysisSummary:
    return AnalysisSummary(
        run_id=run_id,
        exp_id=exp_id,
        method_version=method_version,
        status="needs_info",
        missing_fields=[],
        quality_flags=[],
        metrics={"module_state": "前置骨架預覽（待認領實作）"},
        result_table=[
            {"sample_id": "SAMPLE-1", "note": f"{title} 卡帶空殼已就緒，待組員認領填入計算邏輯。"}
        ],
        plotly_payload={
            "traces": [
                {
                    "x": [1, 2, 3],
                    "y": [0.2, 0.45, 0.7],
                    "mode": "markers+lines",
                    "name": f"{title} (預覽示意)",
                }
            ],
            "layout": {
                "title": f"{title} — 統一七頁籤圖表插槽預覽",
                "xaxis": {"title": "自變數 (待卡帶填入單位)"},
                "yaxis": {"title": "觀測訊號 (待卡帶填入單位)"},
            },
        },
        three_sentences=ThreeSentences(
            what_calculated=f"目前為【{title}】前置卡帶空殼預覽。",
            based_on_what="已接通共用七頁籤外殼與 contracts/schemas.py 標準契約。",
            what_cannot_claim="尚未填入該實驗專屬 SciPy 計算公式前，此預覽數值不作科學判讀。",
        ),
    )
