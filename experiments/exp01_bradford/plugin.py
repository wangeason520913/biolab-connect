"""
實驗一：蛋白質定量 (Bradford／BCA) 卡帶空殼
對應任務卡：TASKS.md -> 3-1（一號樣板卡帶・第一版必做）
"""

from __future__ import annotations

from pathlib import Path
from typing import Any

from contracts.base_experiment import BaseExperimentPlugin
from contracts.schemas import (
    AnalysisSummary,
    ObservationRow,
    QualityFlag,
    RunMetadata,
    ThreeSentences,
)
from core.ingest.parser import load_observations_from_csv

FIXTURE_CSV = Path(__file__).resolve().parents[2] / "fixtures" / "bradford_normal.csv"


class Exp01BradfordPlugin(BaseExperimentPlugin):
    exp_id = "exp01_bradford"
    card_number = 1
    title = "蛋白質定量：Bradford／BCA"
    category = "蛋白質與酵素"
    is_implemented = True  # 第一版主推開放模組

    one_line_principle = "讓蛋白質產生可量測的顏色，用已知濃度的標準品建立「顏色深淺對濃度」的換算關係。"
    core_question = "想知道未知樣本有多少蛋白質？"
    input_summary = "標準品濃度 + 吸光值 + 稀釋倍數"
    output_summary = "標準曲線 + 殘差圖 + 原液濃度表"
    method_versions = ["Bradford", "BCA (規格預留)"]

    def get_template_columns(self) -> list[dict[str, str]]:
        return [
            {"name": "sample_id", "label": "樣本編號", "required": "必填"},
            {"name": "sample_role", "label": "角色 (blank/standard/unknown)", "required": "必填"},
            {"name": "known_conc", "label": "已知標準濃度 (mg/mL)", "required": "標準品必填"},
            {"name": "value", "label": "原始吸光值 (OD)", "required": "必填"},
            {"name": "dilution_factor", "label": "稀釋倍數", "required": "回推原液必填"},
            {"name": "biological_repeat_id", "label": "獨立生物重複 ID", "required": "必填"},
            {"name": "technical_repeat_id", "label": "技術重測 ID", "required": "必填"},
        ]

    def get_condition_fields(self) -> list[dict[str, Any]]:
        return [
            {"name": "assay_method", "label": "定量方法", "type": "select", "options": ["Bradford", "BCA"], "default": "Bradford"},
            {"name": "wavelength_nm", "label": "量測波長 (nm)", "type": "number", "default": 595},
            {"name": "standard_protein", "label": "標準蛋白種類", "type": "select", "options": ["BSA", "IgG"], "default": "BSA"},
            {"name": "reagent_batch", "label": "試劑批次號", "type": "text", "default": "LOT-2026A"},
            {"name": "reaction_time_min", "label": "反應時間 (min)", "type": "number", "default": 10},
        ]

    def get_comparability_keys(self) -> dict[str, list[str]]:
        return {
            "must_match": ["assay_method"],
            "stratify_if_diff": ["wavelength_nm", "standard_protein", "reagent_batch"],
            "required_info": ["wavelength_nm", "standard_protein"],
        }

    def load_demo_dataset(self) -> tuple[RunMetadata, list[ObservationRow]]:
        rows = load_observations_from_csv(FIXTURE_CSV)
        meta = RunMetadata(
            run_id="DEMO-BRAD-01",
            exp_id=self.exp_id,
            course_name="生物化學實驗",
            group_id="Group_03",
            method_version="Bradford",
            conditions={
                "assay_method": "Bradford",
                "wavelength_nm": 595,
                "standard_protein": "BSA",
                "reagent_batch": "LOT-2026A",
                "reaction_time_min": 10,
            },
            is_synthetic_demo=True,
        )
        return meta, rows

    def analyze(self, rows: list[ObservationRow], metadata: RunMetadata) -> AnalysisSummary:
        """
        Bradford 分析空殼示範（目前可跑通 04 節基礎流程供網站外殼預覽）。
        TODO(任務 3-1):
        1. 改用 pandas + scipy.stats / curve_fit 完整計算斜率、截距、R² 與每點殘差圖 (residual_traces)。
        2. 實作偏離點偵測（例如 0.4 mg/mL 讀值為 0.20 時標出紅框 OUTLIER_RETAINED，絕不自動刪除）。
        3. 嚴格檢查有效標準範圍（超出最高/最低標準時不硬算原液）與區分生物/技術重複 SD。
        """
        blanks = [r.value for r in rows if r.sample_role == "blank"]
        blank_mean = sum(blanks) / len(blanks) if blanks else 0.0

        stds = [r for r in rows if r.sample_role == "standard" and r.known_conc is not None]
        unknowns = [r for r in rows if r.sample_role == "unknown"]

        std_x = [float(r.known_conc or 0.0) for r in stds]
        std_y = [round(r.value - blank_mean, 4) for r in stds]

        # 簡易兩點斜率空殼預覽（待任務 3-1 替換為完整 SciPy 最小平方法與殘差檢查）
        slope = 0.8
        if len(std_x) >= 2 and (std_x[-1] - std_x[0]) != 0:
            slope = (std_y[-1] - std_y[0]) / (std_x[-1] - std_x[0])

        flags: list[QualityFlag] = []
        missing_fields: list[str] = []
        result_table: list[dict[str, Any]] = []
        unk_x: list[float] = []
        unk_y: list[float] = []

        for u in unknowns:
            net_od = round(u.value - blank_mean, 4)
            est_conc = round(net_od / slope, 4) if slope else 0.0
            unk_x.append(est_conc)
            unk_y.append(net_od)
            if u.dilution_factor is None:
                missing_fields.append("dilution_factor")
                flags.append(
                    QualityFlag(
                        code="MISSING_DILUTION",
                        severity="warning",
                        sample_id=u.sample_id,
                        message=f"樣本 {u.sample_id} 未填稀釋倍數：僅回報測得濃度 {est_conc:.2f} mg/mL，無法確認原液濃度。",
                    )
                )
                stock_conc = None
            else:
                stock_conc = round(est_conc * u.dilution_factor, 2)

            result_table.append(
                {
                    "sample_id": u.sample_id,
                    "raw_od": u.value,
                    "net_od": net_od,
                    "sample_conc_mg_ml": round(est_conc, 2),
                    "dilution_factor": u.dilution_factor,
                    "stock_conc_mg_ml": stock_conc,
                }
            )

        headline_conc = (
            f"原液估算濃度 {result_table[0]['stock_conc_mg_ml']:.2f} mg/mL（前置骨架預覽）。"
            if result_table and result_table[0]["stock_conc_mg_ml"] is not None
            else "已算出樣本濃度，但缺少稀釋倍數故不推算原液濃度。"
        )

        return AnalysisSummary(
            run_id=metadata.run_id,
            exp_id=self.exp_id,
            method_version=metadata.method_version,
            status="needs_info" if missing_fields else "ok",
            missing_fields=missing_fields,
            quality_flags=flags,
            metrics={"blank_mean": round(blank_mean, 4), "slope_preview": round(slope, 4)},
            result_table=result_table,
            plotly_payload={
                "traces": [
                    {
                        "x": std_x,
                        "y": std_y,
                        "mode": "markers+lines",
                        "name": "標準品 (扣空白)",
                        "text": [r.sample_id for r in stds],
                    },
                    {
                        "x": unk_x,
                        "y": unk_y,
                        "mode": "markers",
                        "name": "未知樣本",
                        "marker": {"size": 11, "symbol": "diamond"},
                        "text": [u.sample_id for u in unknowns],
                    },
                ],
                "layout": {
                    "title": "Bradford 標準曲線（扣空白吸光值 vs 蛋白質濃度）",
                    "xaxis": {"title": "蛋白質濃度 (mg/mL)"},
                    "yaxis": {"title": "淨吸光值 ΔOD595"},
                },
            },
            three_sentences=ThreeSentences(
                what_calculated=headline_conc,
                based_on_what="依據同次標準曲線、已確認空白組均值與稀釋倍數。",
                what_cannot_claim="若無獨立生物重複與外部驗證，不能據此宣稱方法精確度或整體實驗成功。",
            ),
        )

    def get_diagnostic_rules(self) -> list[dict[str, Any]]:
        """TODO(任務 3-1): 擴充完整 6~10 個 Bradford 核對排錯情境樹。"""
        return [
            {
                "question_id": "BRAD-Q1",
                "phenomenon": "核對標準曲線配製方式與個別標準點重複性。",
                "causes": ["連續稀釋累積移液誤差", "單管未混勻或樣本標記未核對", "超出有效線性區間"],
                "prompt": "請問這組標準品是「獨立配製」還是「連續稀釋」得到的？且偏離點是否有重複讀值？",
            }
        ]
