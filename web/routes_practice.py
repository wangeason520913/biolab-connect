"""去識別化案例練習庫空殼路由 (web/routes_practice.py) — 對應任務卡 4-3"""

from __future__ import annotations

from flask import Blueprint, render_template

bp_practice = Blueprint("practice", __name__)


@bp_practice.get("/practice")
def practice_view():
    return render_template("practice.html")
