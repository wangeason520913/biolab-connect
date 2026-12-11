"""實驗四：ELISA (抗體辨識與定量) 卡帶空殼 (對應任務卡：TASKS.md -> 3-4)"""

from __future__ import annotations
from typing import Any
from contracts.base_experiment import BaseExperimentPlugin
from contracts.schemas import AnalysisSummary, ObservationRow, RunMetadata
from experiments._mock_helper import build_placeholder_demo, build_placeholder_summary


class Exp04ElisaPlugin(BaseExperimentPlugin):
    exp_id = "exp04_elisa"
    card_number = 4
    title = "ELISA（抗體辨識與定量）"
    category = "分子檢測"
    is_implemented = False  # TODO(任務 3-4): 完成後改為 True

    one_line_principle = "利用抗體專一辨識特定分子並轉為顏色訊號，以 4PL S 型標準曲線推估未知樣本。"
    core_question = "未知樣本的抗原／抗體濃度是多少？孔盤背景是否均勻？"
    input_summary = "孔位 + 標準濃度 + 吸光值 + 稀釋倍數"
    output_summary = "4PL 標準曲線 + 孔盤熱圖 + 濃度表"
    method_versions = ["Sandwich ELISA (4PL)"]

    def get_template_columns(self) -> list[dict[str, str]]:
        return [{"name": "well_pos", "label": "孔位 (如 A1)", "required": "選填(熱圖必填)"}, {"name": "value", "label": "吸光值 OD", "required": "必填"}]

    def get_condition_fields(self) -> list[dict[str, Any]]:
        return [{"name": "kit_lot", "label": "試劑盒批次", "type": "text", "default": "KIT-01"}, {"name": "wavelength_nm", "label": "波長 (nm)", "type": "number", "default": 450}]

    def get_comparability_keys(self) -> dict[str, list[str]]:
        return {"must_match": [], "stratify_if_diff": ["kit_lot", "wavelength_nm"], "required_info": ["kit_lot"]}

    def load_demo_dataset(self) -> tuple[RunMetadata, list[ObservationRow]]:
        return build_placeholder_demo(self.exp_id, "Sandwich ELISA (4PL)")

    def analyze(self, rows: list[ObservationRow], metadata: RunMetadata) -> AnalysisSummary:
        return build_placeholder_summary(self.exp_id, self.title, metadata.method_version, metadata.run_id)

    def get_diagnostic_rules(self) -> list[dict[str, Any]]:
        return [{"question_id": "ELI-Q1", "phenomenon": "檢視高背景訊號分布。", "causes": ["共通背景偏高", "特定樣本基質干擾"], "prompt": "高訊號是否也同時出現在空白對照孔？"}]
