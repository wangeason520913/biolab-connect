"""
BioLab Connect｜全組跨模組資料契約 (contracts/schemas.py)

⚠️ 警告：本檔案為 4 台電腦串聯的唯一真相來源（Single Source of Truth）。
任何 AI Agent 在未經全組同意前，嚴禁擅自刪改此處的欄位名稱！
"""

from __future__ import annotations

from dataclasses import asdict, dataclass, field
from typing import Any, Literal

SampleRole = Literal[
    "blank",
    "standard",
    "unknown",
    "positive_ctrl",
    "negative_ctrl",
    "marker",
    "reference",
]

ComparabilityState = Literal[
    "comparable",         # 可直接比較（同方法、同標準品、波長一致）
    "stratified",         # 需分層比較（同方法但批次/儀器/標準品不同）
    "insufficient_info",  # 資訊不足（缺少波長、稀釋倍數等關鍵欄位）
    "incomparable",       # 不適合比較（跨方法如 Bradford vs BCA，強制阻擋合併擬合）
]


@dataclass
class ObservationRow:
    """計劃書 p.7 規定之固定資料欄位（嚴格區分生物重複與技術重複）。"""

    run_id: str
    group_id: str
    sample_id: str
    sample_role: SampleRole
    biological_repeat_id: str  # 獨立生物樣本編號（決定獨立樣本數 n）
    technical_repeat_id: str   # 同一樣本技術重測編號（不得混充獨立 n）
    value: float
    unit: str
    known_conc: float | None = None
    dilution_factor: float | None = None
    well_pos: str | None = None
    time_min: float | None = None
    lane_id: str | None = None
    extra: dict[str, Any] = field(default_factory=dict)

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


@dataclass
class RunMetadata:
    """單次實驗分析版本（Run）的條件與操作紀錄；每次重做建立新 run_id 不覆寫原檔。"""

    run_id: str
    exp_id: str
    course_name: str
    group_id: str
    method_version: str
    conditions: dict[str, Any] = field(default_factory=dict)
    operation_events: list[dict[str, str]] = field(default_factory=list)
    parent_run_id: str | None = None
    changed_factors: list[str] = field(default_factory=list)
    is_synthetic_demo: bool = False
    created_at: str = ""

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


@dataclass
class QualityFlag:
    """品質與異常標記（保留偏離點，不自動刪除）。"""

    code: str
    severity: Literal["info", "warning", "blocker"]
    message: str
    sample_id: str | None = None

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


@dataclass
class ThreeSentences:
    """計劃書 p.8 圖表下方必顯示的三句話。"""

    what_calculated: str     # 「算到什麼」
    based_on_what: str       # 「根據什麼」
    what_cannot_claim: str   # 「不能說什麼」

    def to_dict(self) -> dict[str, str]:
        return asdict(self)


@dataclass
class AnalysisSummary:
    """
    所有九大實驗卡帶 (exp01 ~ exp09) 統一吐給「七頁籤網頁外殼」與「AI 小助手」的標準輸出。
    確保圖表與數值表同源，前端不自行重算趨勢線。
    """

    run_id: str
    exp_id: str
    method_version: str
    status: Literal["ok", "needs_info", "error"]
    missing_fields: list[str] = field(default_factory=list)
    quality_flags: list[QualityFlag] = field(default_factory=list)
    metrics: dict[str, Any] = field(default_factory=dict)
    result_table: list[dict[str, Any]] = field(default_factory=list)
    plotly_payload: dict[str, Any] = field(default_factory=dict)
    three_sentences: ThreeSentences = field(
        default_factory=lambda: ThreeSentences(
            what_calculated="尚未執行分析計算。",
            based_on_what="請先確認輸入數據與實驗條件。",
            what_cannot_claim="尚未核對重複性與控制組前，不可直接宣稱實驗結論。",
        )
    )

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


@dataclass
class ComparabilityResult:
    """跨組四態可比較性檢查引擎之標準輸出。"""

    state: ComparabilityState
    state_label: str
    allow_merge_fit: bool
    reason_summary: str
    diff_fields: list[dict[str, Any]] = field(default_factory=list)

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


@dataclass
class DiagnosticQuestion:
    """AI 小助手上半部：單題引導式排錯按鈕題。"""

    question_id: str
    prompt: str
    options: list[str] = field(default_factory=lambda: ["是", "否", "不知道"])

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


@dataclass
class AssistantResponse:
    """
    網頁右側「二合一 AI 小助手」之標準輸出：
    - 上半部：結構化四塊診斷卡 ＋ 單題「是/否/不知道」按鈕追問（離線規則模式亦 100% 可用）
    - 下半部：有科學護欄的自由打字問答回覆 ＋ 快速提問建議標籤
    """

    mode: Literal["online_llm", "offline_rules"]
    mode_badge: str
    observed_phenomenon: str
    evidence_citations: list[str] = field(default_factory=list)
    candidate_causes: list[str] = field(default_factory=list)
    next_question: DiagnosticQuestion | None = None
    chat_reply: str = ""
    quick_suggestions: list[str] = field(default_factory=list)

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


@dataclass
class DilutionPlan:
    """溶液稀釋計算結果（供 Web 與 tkinter GUI 共用）。"""

    stock_conc: float
    target_conc: float
    final_volume: float
    conc_unit: str
    volume_unit: str
    take_stock_volume: float
    add_solvent_volume: float
    warning: str | None = None

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


@dataclass
class PcrMasterMixPlan:
    """PCR 配液計算結果（供 Web 與 tkinter GUI 共用）。"""

    reaction_count: int
    overage_factor: float
    per_tube_volume_ul: float
    shared_components: list[dict[str, Any]] = field(default_factory=list)
    per_tube_template_ul: float = 0.0
    notes: list[str] = field(default_factory=list)

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)
