"""實驗六：SDS-PAGE／Western blot 卡帶空殼 (對應任務卡：TASKS.md -> 3-6)"""

from __future__ import annotations
from typing import Any
from contracts.base_experiment import BaseExperimentPlugin
from contracts.schemas import AnalysisSummary, ObservationRow, RunMetadata
from experiments._mock_helper import build_placeholder_demo, build_placeholder_summary


class Exp06WesternBlotPlugin(BaseExperimentPlugin):
    exp_id = "exp06_western_blot"
    card_number = 6
    title = "SDS-PAGE／Western blot"
    category = "分子檢測"
    is_implemented = False  # TODO(任務 3-6): 完成後改為 True

    one_line_principle = "依分子量分離蛋白質並以抗體專一辨識；扣除背景後以穩定內參進行正規化比較。"
    core_question = "目標蛋白相對於對照組的正規化訊號倍數為何？曝光是否過飽和？"
    input_summary = "泳道目標帶強度 + 背景值 + 內參強度 + 獨立樣本編號"
    output_summary = "背景校正表 + 正規化每樣本點圖"
    method_versions = ["Western Blot Normalization"]

    def get_template_columns(self) -> list[dict[str, str]]:
        return [{"name": "lane_id", "label": "泳道", "required": "必填"}, {"name": "value", "label": "條帶強度 (ImageJ)", "required": "必填"}]

    def get_condition_fields(self) -> list[dict[str, Any]]:
        return [{"name": "loading_control", "label": "內參蛋白／總蛋白", "type": "text", "default": "beta-actin"}, {"name": "exposure_sec", "label": "曝光秒數", "type": "number", "default": 15}]

    def get_comparability_keys(self) -> dict[str, list[str]]:
        return {"must_match": ["loading_control"], "stratify_if_diff": ["exposure_sec"], "required_info": ["loading_control"]}

    def load_demo_dataset(self) -> tuple[RunMetadata, list[ObservationRow]]:
        return build_placeholder_demo(self.exp_id, "Western Blot Normalization")

    def analyze(self, rows: list[ObservationRow], metadata: RunMetadata) -> AnalysisSummary:
        return build_placeholder_summary(self.exp_id, self.title, metadata.method_version, metadata.run_id)

    def get_diagnostic_rules(self) -> list[dict[str, Any]]:
        return [{"question_id": "WB-Q1", "phenomenon": "檢視正規化基準之可靠性。", "causes": ["內參本身隨處理組改變", "影像過曝飽和"], "prompt": "內參蛋白在各處理組之間的強度是否保持穩定未改變？"}]
