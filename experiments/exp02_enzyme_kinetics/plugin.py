"""實驗二：酵素動力學 卡帶空殼 (對應任務卡：TASKS.md -> 3-2)"""

from __future__ import annotations
from typing import Any
from contracts.base_experiment import BaseExperimentPlugin
from contracts.schemas import AnalysisSummary, ObservationRow, RunMetadata
from experiments._mock_helper import build_placeholder_demo, build_placeholder_summary


class Exp02EnzymeKineticsPlugin(BaseExperimentPlugin):
    exp_id = "exp02_enzyme_kinetics"
    card_number = 2
    title = "酵素動力學 (Michaelis–Menten)"
    category = "蛋白質與酵素"
    is_implemented = False  # TODO(任務 3-2): 完成後改為 True

    one_line_principle = "測量受質濃度改變時的初始反應速度，了解酵素反應如何接近飽和。"
    core_question = "酵素的 Km 與 Vmax 是多少？初速區段選得合理嗎？"
    input_summary = "受質濃度 + 時間訊號或初速 + 酵素用量"
    output_summary = "訊號–時間圖 + 初速–受質濃度擬合 + Km / Vmax"
    method_versions = ["Michaelis-Menten"]

    def get_template_columns(self) -> list[dict[str, str]]:
        return [{"name": "substrate_conc", "label": "受質濃度 [S]", "required": "必填"}, {"name": "value", "label": "初速或訊號值", "required": "必填"}]

    def get_condition_fields(self) -> list[dict[str, Any]]:
        return [{"name": "temperature_c", "label": "反應溫度 (°C)", "type": "number", "default": 37}, {"name": "ph", "label": "緩衝液 pH", "type": "number", "default": 7.4}]

    def get_comparability_keys(self) -> dict[str, list[str]]:
        return {"must_match": [], "stratify_if_diff": ["temperature_c", "ph"], "required_info": ["temperature_c", "ph"]}

    def load_demo_dataset(self) -> tuple[RunMetadata, list[ObservationRow]]:
        return build_placeholder_demo(self.exp_id, "Michaelis-Menten")

    def analyze(self, rows: list[ObservationRow], metadata: RunMetadata) -> AnalysisSummary:
        return build_placeholder_summary(self.exp_id, self.title, metadata.method_version, metadata.run_id)

    def get_diagnostic_rules(self) -> list[dict[str, Any]]:
        return [{"question_id": "KIN-Q1", "phenomenon": "檢視初速計算所選取的時間區間。", "causes": ["全程平均導致受質消耗彎曲被納入"], "prompt": "初速是用早期線性時間區間算的嗎？"}]
