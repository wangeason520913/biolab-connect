"""二合一網頁 AI 小助手與可比較性檢查 JSON API (web/routes_api.py) — 對應任務卡 2-2"""

from __future__ import annotations

from flask import Blueprint, jsonify, request

from core.ai_assistant.engine import build_assistant_response
from experiments.registry import get_experiment

bp_api = Blueprint("api", __name__, url_prefix="/api")


@bp_api.post("/assistant")
def assistant_interact():
    """
    接收前端右側「二合一 AI 小助手」的按鈕回答 (`selected_answer`) 或自由提問 (`user_message`)，
    結合當前實驗數據摘要回傳護欄診斷與對話文字。
    """
    payload = request.get_json(silent=True) or {}
    exp_id = payload.get("exp_id", "exp01_bradford")
    selected_answer = payload.get("selected_answer")
    user_message = payload.get("user_message")

    plugin = get_experiment(exp_id)
    if plugin is None:
        return jsonify({"error": f"未知實驗 ID: {exp_id}"}), 404

    demo_meta, demo_rows = plugin.load_demo_dataset()
    summary = plugin.analyze(demo_rows, demo_meta)
    resp = build_assistant_response(
        summary=summary,
        diagnostic_rules=plugin.get_diagnostic_rules(),
        selected_answer=selected_answer,
        user_message=user_message,
    )
    return jsonify(resp.to_dict())
