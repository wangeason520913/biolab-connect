"""實驗九：蛋白質純化與分餾 卡帶空殼 (對應任務卡：TASKS.md -> 3-9)"""

from __future__ import annotations
from typing import Any
from contracts.base_experiment import BaseExperimentPlugin
from contracts.schemas import AnalysisSummary, ObservationRow, RunMetadata
from experiments._mock_helper import build_placeholder_demo, build_placeholder_summary


class Exp09PurificationPlugin(BaseExperimentPlugin):
    exp_id = "exp09_purification"
    card_number = 9
    title = "蛋白質純化與分餾"
    category = "培養與分離"
    is_implemented = False  # TODO(任務 3-9): 完成後改為 True

    one_line_principle = "依分子特性分段收集，追蹤每步總蛋白與總目標活性，衡量回收率與純化倍數的取捨。"
    core_question = "合併哪些分餾管最能兼顧比活性提升與總活性回收率？"
    input_summary = "純化步驟/分餾 ID + 體積 mL + 蛋白濃度 + 活性 U/mL"
    output_summary = "分餾訊號圖 + 標準純化表 (比活性、回收率%、純化倍數)"
    method_versions = ["Purification Table"]

    def get_template_columns(self) -> list[dict[str, str]]:
        return [{"name": "sample_id", "label": "純化步驟／分餾編號", "required": "必填"}, {"name": "value", "label": "活性濃度 (U/mL)", "required": "必填"}]

    def get_condition_fields(self) -> list[dict[str, Any]]:
        return [{"name": "unit_definition", "label": "活性單位 U 定義與測定條件", "type": "text", "default": "標準課堂講義條件"}]

    def get_comparability_keys(self) -> dict[str, list[str]]:
        return {"must_match": ["unit_definition"], "stratify_if_diff": [], "required_info": ["unit_definition"]}

    def load_demo_dataset(self) -> tuple[RunMetadata, list[ObservationRow]]:
        return build_placeholder_demo(self.exp_id, "Purification Table")

    def analyze(self, rows: list[ObservationRow], metadata: RunMetadata) -> AnalysisSummary:
        return build_placeholder_summary(self.exp_id, self.title, metadata.method_version, metadata.run_id)

    def get_diagnostic_rules(self) -> list[dict[str, Any]]:
        return [{"question_id": "PUR-Q1", "phenomenon": "檢視各步驟之回收率或比活性變化（如回收率 > 100%）。", "causes": ["步驟間體積或稀釋倍數單位漏乘", "粗萃液中抑制物被移除"], "prompt": "每一個純化步驟在測酵素活性時的反應條件與單位定義都完全相同嗎？"}]
