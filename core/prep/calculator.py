"""
溶液稀釋與 PCR 配液純計算核心空殼 (core/prep/calculator.py)
對應任務卡：TASKS.md -> 4-1

⚠️ 網頁版 (`/prep`) 與桌面版 (`gui/prep_tkinter.py`) 必須共同呼叫此檔案中的函式，確保算式單一來源！
"""

from __future__ import annotations

from contracts.schemas import DilutionPlan, PcrMasterMixPlan


def calculate_dilution(
    stock_conc: float,
    target_conc: float,
    final_volume: float,
    conc_unit: str = "mg/mL",
    volume_unit: str = "mL",
) -> DilutionPlan:
    """
    依據 C1 * V1 = C2 * V2 計算取用母液體積與補加溶劑體積。
    TODO(任務 4-1): 加入最小吸取體積警示（如 < 1 uL 建議先做中間稀釋）與單位換算。
    """
    if stock_conc <= 0 or target_conc < 0 or final_volume <= 0:
        raise ValueError("濃度與終體積必須大於 0。")
    if target_conc > stock_conc:
        raise ValueError("目標濃度不可高於儲備母液濃度。")

    v1 = round((target_conc * final_volume) / stock_conc, 4)
    solvent = round(final_volume - v1, 4)
    return DilutionPlan(
        stock_conc=stock_conc,
        target_conc=target_conc,
        final_volume=final_volume,
        conc_unit=conc_unit,
        volume_unit=volume_unit,
        take_stock_volume=v1,
        add_solvent_volume=solvent,
    )


def calculate_pcr_master_mix(
    reaction_count: int,
    per_tube_volume_ul: float = 25.0,
    template_ul: float = 2.0,
    overage_factor: float = 1.1,
) -> PcrMasterMixPlan:
    """
    計算 PCR 共用 Master Mix 與個別管模板添加量（空殼示範版）。
    TODO(任務 4-1): 支援自訂各成分儲備濃度/目標濃度（Buffer, dNTP, Forward/Reverse Primer, Polymerase）。
    """
    if reaction_count < 1:
        raise ValueError("反應管數至少為 1 管。")

    eff_n = round(reaction_count * overage_factor, 2)
    shared = [
        {"name": "2X PCR Master Mix", "per_tube_ul": per_tube_volume_ul * 0.5, "total_ul": round(per_tube_volume_ul * 0.5 * eff_n, 2)},
        {"name": "Forward Primer (10 uM)", "per_tube_ul": 1.0, "total_ul": round(1.0 * eff_n, 2)},
        {"name": "Reverse Primer (10 uM)", "per_tube_ul": 1.0, "total_ul": round(1.0 * eff_n, 2)},
        {
            "name": "Nuclease-free Water",
            "per_tube_ul": round(per_tube_volume_ul * 0.5 - 2.0 - template_ul, 2),
            "total_ul": round((per_tube_volume_ul * 0.5 - 2.0 - template_ul) * eff_n, 2),
        },
    ]
    return PcrMasterMixPlan(
        reaction_count=reaction_count,
        overage_factor=overage_factor,
        per_tube_volume_ul=per_tube_volume_ul,
        shared_components=shared,
        per_tube_template_ul=template_ul,
        notes=["請記得納入陽性對照與無模板對照（NTC）管數。"],
    )
