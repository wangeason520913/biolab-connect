"""
BioLab Connect｜九大實驗卡帶共用基底介面 (contracts/base_experiment.py)

所有位於 `experiments/exp01_*` ~ `experiments/exp09_*` 的實驗小任務皆繼承此類別，
使七頁籤網頁外殼 (`web/`) 能用完全一致的版面渲染任一個實驗。
"""

from __future__ import annotations

from abc import ABC, abstractmethod
from typing import Any

from .schemas import AnalysisSummary, ObservationRow, RunMetadata


class BaseExperimentPlugin(ABC):
    """單一實驗卡帶的標準插槽介面。"""

    exp_id: str = ""
    card_number: int = 0
    title: str = ""
    category: str = ""  # "蛋白質與酵素" | "分子檢測" | "培養與分離"
    is_implemented: bool = False  # 完成實作並通過測試後改為 True，首頁即亮綠燈開放

    one_line_principle: str = ""
    core_question: str = ""
    input_summary: str = ""
    output_summary: str = ""
    method_versions: list[str] = []

    @abstractmethod
    def get_template_columns(self) -> list[dict[str, str]]:
        """回傳頁籤 1 & 2 所需之 CSV 範本欄位說明清單，每項含 name / label / required。"""

    @abstractmethod
    def get_condition_fields(self) -> list[dict[str, Any]]:
        """回傳頁籤 3（條件與紀錄）的表單欄位規格，同時供跨組可比性引擎核對關鍵條件。"""

    @abstractmethod
    def get_comparability_keys(self) -> dict[str, list[str]]:
        """
        回傳跨組比較檢查鍵：
        - `must_match`: 不同則判定為 `incomparable` 或強制分層之核心欄位
        - `stratify_if_diff`: 不同則判定為 `stratified`（需分層比較）的欄位
        - `required_info`: 缺漏則判定為 `insufficient_info` 的必填條件
        """

    @abstractmethod
    def load_demo_dataset(self) -> tuple[RunMetadata, list[ObservationRow]]:
        """回傳標註明確的「教學合成示範數據」，供首頁與頁籤一鍵載入體驗。"""

    @abstractmethod
    def analyze(
        self,
        rows: list[ObservationRow],
        metadata: RunMetadata,
    ) -> AnalysisSummary:
        """執行該實驗的科學計算、品質旗標檢查，並產出同源表格與 Plotly 圖表 JSON。"""

    @abstractmethod
    def get_diagnostic_rules(self) -> list[dict[str, Any]]:
        """回傳該實驗專屬的 6~10 個核對排錯追問情境規則，供右側二合一 AI 小助手使用。"""

    def to_card_dict(self) -> dict[str, Any]:
        """轉換為首頁實驗目錄卡片顯示所需字典。"""
        return {
            "exp_id": self.exp_id,
            "card_number": self.card_number,
            "title": self.title,
            "category": self.category,
            "is_implemented": self.is_implemented,
            "status_text": "第一版已開放" if self.is_implemented else "第二階段規劃中（可預覽規格）",
            "one_line_principle": self.one_line_principle,
            "core_question": self.core_question,
            "input_summary": self.input_summary,
            "output_summary": self.output_summary,
        }
