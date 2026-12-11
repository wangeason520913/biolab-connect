"""溶液稀釋與 PCR 配液計算網頁路由 (web/routes_prep.py) — 對應任務卡 4-1"""

from __future__ import annotations

from flask import Blueprint, render_template, request

from core.prep.calculator import calculate_dilution, calculate_pcr_master_mix

bp_prep = Blueprint("prep", __name__)


@bp_prep.route("/prep", methods=["GET", "POST"])
def prep_view():
    dilution_result = None
    pcr_result = None
    error_msg = None

    if request.method == "POST":
        form_type = request.form.get("form_type", "dilution")
        try:
            if form_type == "dilution":
                dilution_result = calculate_dilution(
                    stock_conc=float(request.form.get("stock_conc", 10.0)),
                    target_conc=float(request.form.get("target_conc", 2.0)),
                    final_volume=float(request.form.get("final_volume", 5.0)),
                ).to_dict()
            else:
                pcr_result = calculate_pcr_master_mix(
                    reaction_count=int(request.form.get("reaction_count", 8)),
                ).to_dict()
        except Exception as exc:
            error_msg = str(exc)

    return render_template(
        "prep.html",
        dilution_result=dilution_result,
        pcr_result=pcr_result,
        error_msg=error_msg,
    )
