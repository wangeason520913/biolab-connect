"""實驗五：PCR 配液與 DNA 電泳 卡帶空殼 (對應任務卡：TASKS.md -> 3-5)"""

from __future__ import annotations
from typing import Any
from contracts.base_experiment import BaseExperimentPlugin
from contracts.schemas import AnalysisSummary, ObservationRow, RunMetadata
from experiments._mock_helper import build_placeholder_demo, build_placeholder_summary


class Exp05PcrGelPlugin(BaseExperimentPlugin):
    exp_id = "exp05_pcr_gel"
    card_number = 5
    title = "PCR 配液與 DNA 電泳"
    category = "分子檢測"
    is_implemented = False  # TODO(任務 3-5): 完成後改為 True

    one_line_principle = "PCR 擴增指定 DNA 區段；電泳依長度分離片段，與同膠已知 Ladder 比對估算大小。"
    core_question = "產物片段長度是否符合預期？陽性與無模板對照是否正常？"
    input_summary = "Ladder 已知長度與遷移距離 + 樣本條帶位置 + 對照紀錄"
    output_summary = "配液表 + 距離對 log10(bp) 校正曲線 + 片段大小估算表"
    method_versions = ["Endpoint PCR + Agarose Gel"]

    def get_template_columns(self) -> list[dict[str, str]]:
        return [{"name": "lane_id", "label": "泳道編號", "required": "必填"}, {"name": "value", "label": "遷移距離 (px/mm)", "required": "必填"}]

    def get_condition_fields(self) -> list[dict[str, Any]]:
        return [{"name": "gel_percent", "label": "膠體濃度 (%)", "type": "number", "default": 1.5}, {"name": "gel_id", "label": "凝膠編號 (禁跨膠混用)", "type": "text", "default": "GEL-01"}]

    def get_comparability_keys(self) -> dict[str, list[str]]:
        return {"must_match": ["gel_id"], "stratify_if_diff": ["gel_percent"], "required_info": ["gel_id"]}

    def load_demo_dataset(self) -> tuple[RunMetadata, list[ObservationRow]]:
        return build_placeholder_demo(self.exp_id, "Endpoint PCR + Agarose Gel")

    def analyze(self, rows: list[ObservationRow], metadata: RunMetadata) -> AnalysisSummary:
        return build_placeholder_summary(self.exp_id, self.title, metadata.method_version, metadata.run_id)

    def get_diagnostic_rules(self) -> list[dict[str, Any]]:
        return [{"question_id": "PCR-Q1", "phenomenon": "目標泳道未見預期條帶或出現額外條帶。", "causes": ["共通擴增條件異常", "無模板對照污染或引子二聚體"], "prompt": "同次實驗的「陽性對照」有出現預期條帶嗎？"}]
