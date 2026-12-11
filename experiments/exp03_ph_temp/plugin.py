"""實驗三：pH／溫度對酵素活性的影響 卡帶空殼 (對應任務卡：TASKS.md -> 3-3)"""

from __future__ import annotations
from typing import Any
from contracts.base_experiment import BaseExperimentPlugin
from contracts.schemas import AnalysisSummary, ObservationRow, RunMetadata
from experiments._mock_helper import build_placeholder_demo, build_placeholder_summary


class Exp03PhTempPlugin(BaseExperimentPlugin):
    exp_id = "exp03_ph_temp"
    card_number = 3
    title = "pH／溫度對活性的影響"
    category = "蛋白質與酵素"
    is_implemented = False  # TODO(任務 3-3): 完成後改為 True

    one_line_principle = "一次改變一個環境條件（pH 或溫度），觀察特定方法下的酵素反應速度變化。"
    core_question = "在已測試條件中，哪個 pH 或溫度下的觀察活性最高？"
    input_summary = "pH 或溫度 + 初速/終點訊號 + 緩衝液種類"
    output_summary = "原始/相對活性點圖 + 條件混雜檢查"
    method_versions = ["pH 活性測試", "溫度活性測試"]

    def get_template_columns(self) -> list[dict[str, str]]:
        return [{"name": "condition_val", "label": "pH 或溫度值", "required": "必填"}, {"name": "value", "label": "活性訊號", "required": "必填"}]

    def get_condition_fields(self) -> list[dict[str, Any]]:
        return [{"name": "assay_mode", "label": "量測模式", "type": "select", "options": ["反應當下溫度", "預先保溫後剩餘活性"], "default": "反應當下溫度"}]

    def get_comparability_keys(self) -> dict[str, list[str]]:
        return {"must_match": ["assay_mode"], "stratify_if_diff": ["buffer_system"], "required_info": ["assay_mode"]}

    def load_demo_dataset(self) -> tuple[RunMetadata, list[ObservationRow]]:
        return build_placeholder_demo(self.exp_id, "pH 活性測試")

    def analyze(self, rows: list[ObservationRow], metadata: RunMetadata) -> AnalysisSummary:
        return build_placeholder_summary(self.exp_id, self.title, metadata.method_version, metadata.run_id)

    def get_diagnostic_rules(self) -> list[dict[str, Any]]:
        return [{"question_id": "PHT-Q1", "phenomenon": "確認溫度實驗屬於反應條件或熱穩定性測試。", "causes": ["更換緩衝液同時改變離子成分"], "prompt": "你比較的是反應當下溫度，還是預先保溫後的剩餘活性？"}]
