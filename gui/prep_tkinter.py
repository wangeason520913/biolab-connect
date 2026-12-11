"""
離線桌面配液小工具空殼 (gui/prep_tkinter.py)
對應任務卡：TASKS.md -> 4-1

直接呼叫 `core.prep.calculator`，確保與網頁版算式 100% 同源。
執行方式：`python -m gui.prep_tkinter`
"""

from __future__ import annotations

import tkinter as tk
from tkinter import messagebox, ttk

from core.prep.calculator import calculate_dilution


def launch_gui() -> None:
    """啟動簡易配液 tkinter 視窗（空殼基底，待任務 4-1 擴充 PCR Master Mix 分頁）。"""
    root = tk.Tk()
    root.title("BioLab Connect｜簡易配液計算器 (離線桌面版)")
    root.geometry("420x300")

    frm = ttk.Frame(root, padding=16)
    frm.pack(fill="both", expand=True)

    ttk.Label(frm, text="C1V1 = C2V2 溶液稀釋試算", font=("Microsoft JhengHei", 12, "bold")).grid(
        row=0, column=0, columnspan=2, pady=(0, 12), sticky="w"
    )

    c1_var = tk.StringVar(value="10.0")
    c2_var = tk.StringVar(value="2.0")
    v2_var = tk.StringVar(value="5.0")
    result_var = tk.StringVar(value="請輸入數值後點擊計算")

    for idx, (label, var) in enumerate(
        [("儲備濃度 C1 (mg/mL):", c1_var), ("目標濃度 C2 (mg/mL):", c2_var), ("終體積 V2 (mL):", v2_var)],
        start=1,
    ):
        ttk.Label(frm, text=label).grid(row=idx, column=0, sticky="w", pady=4)
        ttk.Entry(frm, textvariable=var, width=18).grid(row=idx, column=1, sticky="ew", pady=4)

    def on_calc() -> None:
        try:
            plan = calculate_dilution(float(c1_var.get()), float(c2_var.get()), float(v2_var.get()))
            result_var.set(
                f"取母液：{plan.take_stock_volume} {plan.volume_unit}\n"
                f"補溶劑：{plan.add_solvent_volume} {plan.volume_unit}"
            )
        except Exception as exc:
            messagebox.showerror("輸入錯誤", str(exc))

    ttk.Button(frm, text="開始計算", command=on_calc).grid(row=4, column=0, columnspan=2, pady=12)
    ttk.Label(frm, textvariable=result_var, foreground="#0b5cad").grid(row=5, column=0, columnspan=2, sticky="w")

    root.mainloop()


if __name__ == "__main__":
    launch_gui()
