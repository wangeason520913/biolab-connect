"""所有實驗共用的七頁籤工作區路由 (web/routes_workspace.py) — 對應任務卡 1-1"""

from __future__ import annotations

from flask import Blueprint, abort, render_template

from core.ai_assistant.engine import build_assistant_response
from experiments.registry import get_experiment, list_all_experiments

bp_workspace = Blueprint("workspace", __name__)


@bp_workspace.get("/experiment/<exp_id>")
def experiment_view(exp_id: str):
    plugin = get_experiment(exp_id)
    if plugin is None:
        abort(404, description=f"找不到實驗卡帶：{exp_id}")

    demo_meta, demo_rows = plugin.load_demo_dataset()
    summary = plugin.analyze(demo_rows, demo_meta)
    assistant = build_assistant_response(summary, plugin.get_diagnostic_rules())

    return render_template(
        "workspace.html",
        plugin=plugin,
        all_plugins=list_all_experiments(),
        meta=demo_meta,
        rows=demo_rows,
        summary=summary.to_dict(),
        assistant=assistant.to_dict(),
    )
