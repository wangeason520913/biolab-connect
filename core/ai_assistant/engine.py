"""
網頁右側「二合一 AI 小助手」引擎空殼 (core/ai_assistant/engine.py)
對應任務卡：TASKS.md -> 2-2

設計架構：
1. 上半部（按鈕引導排錯）：由 Python 算出的 AnalysisSummary 與實驗規則樹產出四塊診斷結論 +「是/否/不知道」單題按鈕。
2. 下半部（有科學護欄的自由對話）：若本機 .env 設有 GEMINI_API_KEY，透過 requests 呼叫 Gemini REST API，
   並強制注入當前實驗數據摘要與科學紅線 System Prompt；若無金鑰或斷網，自動降級為「離線規則提示模式」。
"""

from __future__ import annotations

import os
from typing import Any

import requests

from contracts.schemas import AnalysisSummary, AssistantResponse, DiagnosticQuestion

GUARDRAIL_SYSTEM_PROMPT = """你是 BioLab Connect 生化實驗學習平台的科學助教小助手。
請嚴格遵守以下科學護欄：
1. 只能根據系統提供的「當前實驗結構化證據摘要」與標準生化原理回答。
2. 缺少操作紀錄或重複數據時，請明確提醒學生補查紀錄，絕對不可瞎猜「吸量管壞掉」或捏造未校準的錯誤百分比機率。
3. 不替學生的實驗貼上「失敗」標籤，也不建議學生為了讓 R² 變漂亮而刪除偏離點。
4. 回答請精簡、有條理（150 字以內為佳）。
"""


def build_assistant_response(
    summary: AnalysisSummary,
    diagnostic_rules: list[dict[str, Any]],
    selected_answer: str | None = None,
    user_message: str | None = None,
) -> AssistantResponse:
    """
    產出二合一 AI 小助手的標準回應（空殼基底版，已內建離線降級保護）。
    TODO(任務 2-2): 深化多輪追問狀態推進（依學生回答「是/否/不知道」切換下一題）與證據卡引用。
    """
    first_rule = diagnostic_rules[0] if diagnostic_rules else {
        "question_id": "Q-DEFAULT",
        "phenomenon": "已完成基本數據讀取，可進一步核對空白組與重複測量紀錄。",
        "causes": ["配製稀釋紀錄待確認", "標準品與樣本基質差異"],
        "prompt": "請問本次標準品是獨立配製還是連續稀釋？",
    }

    evidence_list = [f.message for f in summary.quality_flags] or [
        f"分析狀態：{summary.status}（方法：{summary.method_version}）"
    ]
    if summary.missing_fields:
        evidence_list.append(f"缺漏欄位：{', '.join(summary.missing_fields)}")

    next_q = DiagnosticQuestion(
        question_id=first_rule.get("question_id", "Q-01"),
        prompt=first_rule.get("prompt", "是否有同次空白與重複讀值紀錄？"),
        options=["是", "否", "不知道"],
    )

    api_key = os.getenv("GEMINI_API_KEY", "").strip()
    model_name = os.getenv("GEMINI_MODEL", "gemini-2.5-flash").strip()
    mode: str = "offline_rules"
    mode_badge = "離線規則提示模式（免 API 保護中）"
    chat_reply = ""

    if selected_answer:
        chat_reply = (
            f"已記錄你的回答「{selected_answer}」。"
            + ("建議優先補查配製紀錄與原始標籤，暫不排除任何數據點。" if selected_answer == "不知道" else "請對照上方證據繼續核對空白與稀釋倍數。")
        )

    if user_message and user_message.strip():
        if api_key:
            llm_text = _call_gemini_rest_api(api_key, model_name, summary, user_message.strip())
            if llm_text:
                mode = "online_llm"
                mode_badge = "AI 連線護欄模式"
                chat_reply = llm_text
            else:
                chat_reply = _offline_fallback_reply(summary, user_message.strip())
        else:
            chat_reply = _offline_fallback_reply(summary, user_message.strip())
    elif api_key:
        mode = "online_llm"
        mode_badge = "AI 連線護欄模式"

    return AssistantResponse(
        mode=mode,  # type: ignore[arg-type]
        mode_badge=mode_badge,
        observed_phenomenon=first_rule.get("phenomenon", "請檢視圖表與殘差分布。"),
        evidence_citations=evidence_list,
        candidate_causes=first_rule.get("causes", ["操作條件未完整記錄"]),
        next_question=next_q,
        chat_reply=chat_reply,
        quick_suggestions=[
            "為什麼偏離點不能直接刪掉？",
            "目前缺少哪些條件會影響比較？",
            "技術重複跟生物重複差在哪？",
        ],
    )


def _call_gemini_rest_api(
    api_key: str,
    model_name: str,
    summary: AnalysisSummary,
    user_message: str,
) -> str | None:
    """透過 requests 直接呼叫 Gemini REST API（失敗或斷網時安全回傳 None 觸發離線降級）。"""
    url = f"https://generativelanguage.googleapis.com/v1beta/models/{model_name}:generateContent?key={api_key}"
    context_text = (
        f"【當前實驗證據摘要】\n"
        f"- 實驗 ID: {summary.exp_id} ({summary.method_version})\n"
        f"- 狀態: {summary.status}, 缺漏欄位: {summary.missing_fields}\n"
        f"- 品質旗標: {[f.to_dict() for f in summary.quality_flags]}\n"
        f"- 關鍵指標: {summary.metrics}\n"
        f"- 三句話結論: {summary.three_sentences.to_dict()}\n\n"
        f"【學生提問】\n{user_message}"
    )
    payload = {
        "system_instruction": {"parts": [{"text": GUARDRAIL_SYSTEM_PROMPT}]},
        "contents": [{"parts": [{"text": context_text}]}],
    }
    try:
        resp = requests.post(url, json=payload, timeout=12)
        if resp.status_code != 200:
            return None
        data = resp.json()
        return data["candidates"][0]["content"]["parts"][0]["text"].strip()
    except Exception:
        return None


def _offline_fallback_reply(summary: AnalysisSummary, user_message: str) -> str:
    """無 API Key 或斷網時的科學規則保底回覆。"""
    flags_txt = "；".join(f.message for f in summary.quality_flags) or "目前無明顯超標旗標"
    return (
        f"【離線規則提示】針對你的問題「{user_message}」：\n"
        f"系統檢視當前證據（{flags_txt}）。依平台科學規範，異常點應保留並核對配製紀錄與空白對照，"
        f"不可為了提高 R² 直接刪除點位；若缺少獨立生物重複，亦不可直接宣稱統計顯著。"
    )
