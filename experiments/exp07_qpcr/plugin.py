"""實驗七：qPCR 相對表現量 卡帶空殼 (對應任務卡：TASKS.md -> 3-7)"""

from __future__ import annotations
from typing import Any
from contracts.base_experiment import BaseExperimentPlugin
from contracts.schemas import AnalysisSummary, ObservationRow, RunMetadata
from experiments._mock_helper import build_placeholder_demo, build_placeholder_summary


class Exp07QpcrPlugin(BaseExperimentPlugin):
    exp_id = "exp07_qpcr"
    card_number = 7
    title = "qPCR 相對表現量 (ΔΔCq)"
    category = "分子檢測"
    is_implemented = False  # TODO(任務 3-7): 完成後改為 True

    one_line_principle = "追蹤螢光跨過門檻的循環數 Cq，在符合擴增效率假設下比較目標基因相對表現量。"
    core_question = "處理組相對於校準組的目標基因相對表現倍數為何？"
    input_summary = "生物樣本 ID + 目標/參考基因 Cq + 陰性對照 + 校準組"
    output_summary = "Cq 重複散點 + ΔCq 點圖 + 相對表現量圖"
    method_versions = ["2^(-ΔΔCq)"]

    def get_template_columns(self) -> list[dict[str, str]]:
        return [{"name": "gene_name", "label": "基因名稱", "required": "必填"}, {"name": "value", "label": "Cq 值 (未檢出請留空勿填0)", "required": "必填"}]

    def get_condition_fields(self) -> list[dict[str, Any]]:
        return [{"name": "reference_gene", "label": "參考基因", "type": "text", "default": "GAPDH"}, {"name": "calibrator_group", "label": "校準對照組", "type": "text", "default": "Control"}]

    def get_comparability_keys(self) -> dict[str, list[str]]:
        return {"must_match": ["reference_gene"], "stratify_if_diff": ["calibrator_group"], "required_info": ["reference_gene", "calibrator_group"]}

    def load_demo_dataset(self) -> tuple[RunMetadata, list[ObservationRow]]:
        return build_placeholder_demo(self.exp_id, "2^(-ΔΔCq)")

    def analyze(self, rows: list[ObservationRow], metadata: RunMetadata) -> AnalysisSummary:
        return build_placeholder_summary(self.exp_id, self.title, metadata.method_version, metadata.run_id)

    def get_diagnostic_rules(self) -> list[dict[str, Any]]:
        return [{"question_id": "QPCR-Q1", "phenomenon": "出現未檢出孔位或技術重複落差偏大。", "causes": ["模板濃度極低", "未確認擴增效率假設"], "prompt": "未檢出（Undetermined）是出現在目標基因、參考基因，還是陰性對照（NTC）？"}]
