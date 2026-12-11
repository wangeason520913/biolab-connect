"""實驗八：微生物生長曲線 (OD600) 卡帶空殼 (對應任務卡：TASKS.md -> 3-8)"""

from __future__ import annotations
from typing import Any
from contracts.base_experiment import BaseExperimentPlugin
from contracts.schemas import AnalysisSummary, ObservationRow, RunMetadata
from experiments._mock_helper import build_placeholder_demo, build_placeholder_summary


class Exp08GrowthCurvePlugin(BaseExperimentPlugin):
    exp_id = "exp08_growth_curve"
    card_number = 8
    title = "微生物生長曲線 (OD600)"
    category = "培養與分離"
    is_implemented = False  # TODO(任務 3-8): 完成後改為 True

    one_line_principle = "以培養液濁度 OD600 追蹤生長變化，於指數生長期求比生長速率 μ 與倍增時間。"
    core_question = "菌株在特定培養條件下的指數生長期斜率 μ 與倍增時間是多少？"
    input_summary = "時間點 + OD600 + 培養基空白 + 高濁度稀釋倍數"
    output_summary = "OD–時間圖 + ln(校正OD)半對數圖 + 倍增時間"
    method_versions = ["OD600 Exponential Fit"]

    def get_template_columns(self) -> list[dict[str, str]]:
        return [{"name": "time_min", "label": "時間 (min/hr)", "required": "必填"}, {"name": "value", "label": "OD600 讀值", "required": "必填"}]

    def get_condition_fields(self) -> list[dict[str, Any]]:
        return [{"name": "strain", "label": "菌種名稱", "type": "text", "default": "E. coli"}, {"name": "medium", "label": "培養基與溫度", "type": "text", "default": "LB, 37°C"}]

    def get_comparability_keys(self) -> dict[str, list[str]]:
        return {"must_match": ["strain"], "stratify_if_diff": ["medium"], "required_info": ["strain", "medium"]}

    def load_demo_dataset(self) -> tuple[RunMetadata, list[ObservationRow]]:
        return build_placeholder_demo(self.exp_id, "OD600 Exponential Fit")

    def analyze(self, rows: list[ObservationRow], metadata: RunMetadata) -> AnalysisSummary:
        return build_placeholder_summary(self.exp_id, self.title, metadata.method_version, metadata.run_id)

    def get_diagnostic_rules(self) -> list[dict[str, Any]]:
        return [{"question_id": "GRW-Q1", "phenomenon": "後期高濁度讀值趨平，需區分真實穩定期或分光光度計飽和。", "causes": ["超過儀器線性上限未稀釋量測"], "prompt": "高濁度時間點（如 OD > 0.8）是否有先稀釋後再測並填寫稀釋倍數？"}]
