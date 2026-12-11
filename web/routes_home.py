"""首頁實驗目錄路由 (web/routes_home.py) — 對應任務卡 1-1"""

from __future__ import annotations

from flask import Blueprint, render_template

from experiments.registry import list_all_experiments
from web.db import list_recent_runs

bp_home = Blueprint("home", __name__)


@bp_home.get("/")
def index():
    cards = [p.to_card_dict() for p in list_all_experiments()]
    grouped = {
        "蛋白質與酵素": [c for c in cards if c["category"] == "蛋白質與酵素"],
        "分子檢測": [c for c in cards if c["category"] == "分子檢測"],
        "培養與分離": [c for c in cards if c["category"] == "培養與分離"],
    }
    recent_runs = list_recent_runs(limit=6)
    return render_template("home.html", grouped_cards=grouped, recent_runs=recent_runs)
