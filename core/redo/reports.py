"""匯出已保存的分析快照；不重新計算科學結果。"""

from __future__ import annotations

import csv
import html
import io
import json
from typing import TYPE_CHECKING, Any

from openpyxl import Workbook

from core.ingest.parser import REPORT_ESCAPE_COLUMN
from .versioning import compare_redo_runs

if TYPE_CHECKING:
    from web.db import StoredRun


_OBSERVATION_COLUMNS = [
    "run_id", "group_id", "sample_id", "sample_role", "biological_repeat_id",
    "technical_repeat_id", "value", "unit", "known_conc", "dilution_factor",
    "well_pos", "time_min", "lane_id", "extra",
]


def _text(value: Any) -> str:
    if value is None:
        return ""
    if isinstance(value, (dict, list)):
        return json.dumps(value, ensure_ascii=False, allow_nan=False)
    return str(value)


def _spreadsheet_value(value: Any) -> Any:
    if value is None:
        return ""
    if isinstance(value, (dict, list)):
        value = _text(value)
    if isinstance(value, str):
        if value.startswith(("\t", "\r", "\n")) or value.lstrip().startswith(("=", "+", "-", "@")):
            return "'" + value
    return value


def _excel_value(value: Any) -> Any:
    value = _spreadsheet_value(value)
    if isinstance(value, str) and len(value) > 32767:
        raise ValueError("資料超過 Excel 單一儲存格 32767 字元上限，無法完整匯出。")
    return value


def _comparison(run: StoredRun, parent: StoredRun | None) -> dict[str, Any] | None:
    if parent is None:
        return None
    if run.metadata.parent_run_id != parent.metadata.run_id:
        raise ValueError("報告父版本與選定版本不符。")
    return compare_redo_runs(parent.metadata, run.metadata, parent.observations, run.observations,
                             parent.summary, run.summary)


def export_csv(run: StoredRun) -> bytes:
    """匯出 UTF-8 BOM CSV；含公式防護時以 restore_report_csv 還原原值。"""
    out = io.StringIO(newline="")
    records = []
    has_escapes = False
    for row in run.observations:
        original = row.to_dict()
        record = {key: _spreadsheet_value(value) for key, value in original.items()}
        escaped = [key for key, value in original.items()
                   if isinstance(value, str) and record[key] != value]
        has_escapes = has_escapes or bool(escaped)
        record[REPORT_ESCAPE_COLUMN] = json.dumps(escaped, ensure_ascii=False)
        records.append(record)
    fields = _OBSERVATION_COLUMNS + ([REPORT_ESCAPE_COLUMN] if has_escapes else [])
    writer = csv.DictWriter(out, fieldnames=fields, extrasaction="ignore")
    writer.writeheader()
    writer.writerows(records)
    return out.getvalue().encode("utf-8-sig")


def _report_sections(run: StoredRun, parent: StoredRun | None) -> list[tuple[str, list[dict[str, Any]]]]:
    meta = run.metadata
    summary = run.summary
    info = {
        "實驗": meta.exp_id, "課程": meta.course_name, "組別": meta.group_id,
        "Run ID": meta.run_id, "建立時間": meta.created_at,
        "資料來源": "教學合成示範" if meta.is_synthetic_demo else "使用者資料",
        "來源檔案": run.source_file.filename if run.source_file else "未保存來源檔案",
        "父版本": meta.parent_run_id, "更動因子": meta.changed_factors, "方法": meta.method_version,
        "分析狀態": summary.status if summary else "沒有已保存的分析快照",
        "缺少欄位": summary.missing_fields if summary else [],
        "指標": summary.metrics if summary else {},
        "三句結論": summary.three_sentences.to_dict() if summary else {},
    }
    if meta.exp_id == "exp01_bradford":
        info["科學限制"] = "Bradford 卡帶目前為前置計算預覽，完整曲線及品質驗證仍待實驗任務完成；結果不可視為正式科學結論。"
    comparison = _comparison(run, parent)
    return [
        ("分析摘要", [info]),
        ("原始數據", [row.to_dict() for row in run.observations]),
        ("實驗條件", [{"欄位": key, "值": value} for key, value in meta.conditions.items()]),
        ("操作紀錄", list(meta.operation_events)),
        ("計算結果", summary.result_table if summary else []),
        ("品質警告", [flag.to_dict() for flag in summary.quality_flags] if summary else []),
        ("重做比較", [comparison] if comparison else (
            [{"說明": "尚未提供父版本，無法產生比較。"}] if meta.parent_run_id else [])),
    ]


def export_xlsx(run: StoredRun, parent: StoredRun | None = None) -> bytes:
    workbook = Workbook()
    workbook.remove(workbook.active)
    try:
        for title, records in _report_sections(run, parent):
            sheet = workbook.create_sheet(title)
            keys = list(dict.fromkeys(key for record in records for key in record))
            if not keys:
                sheet.append(["無資料"])
                continue
            sheet.append([_excel_value(key) for key in keys])
            for record in records:
                sheet.append([_excel_value(record.get(key)) for key in keys])
        output = io.BytesIO()
        workbook.save(output)
        return output.getvalue()
    finally:
        workbook.close()


def _safe_plot(value: Any) -> Any:
    if isinstance(value, str):
        if value.lstrip().lower().startswith(("javascript:", "vbscript:", "data:")):
            raise ValueError("圖表包含不安全的網址。")
        return html.escape(value, quote=True)
    if isinstance(value, list):
        return [_safe_plot(item) for item in value]
    if isinstance(value, dict):
        if {"__proto__", "constructor", "prototype"} & value.keys():
            raise ValueError("圖表包含不安全的欄位。")
        return {key: _safe_plot(item) for key, item in value.items()}
    return value


def export_html(run: StoredRun, parent: StoredRun | None = None, *, experiment_title: str | None = None) -> str:
    """產生可列印 HTML；離線仍顯示表格及摘要。"""
    sections = _report_sections(run, parent)
    title = html.escape(experiment_title or run.metadata.exp_id)
    pieces = [
        '<!doctype html><html lang="zh-Hant"><head><meta charset="utf-8">',
        f"<title>{title} 分析報告</title>",
        "<style>body{font-family:sans-serif;margin:2em}table{border-collapse:collapse;width:100%}"
        "th,td{border:1px solid #bbb;padding:.4em;text-align:left;overflow-wrap:anywhere}"
        "pre{white-space:pre-wrap;overflow-wrap:anywhere}@media print{body{margin:0}}</style></head><body>",
        f"<h1>{title} 分析報告</h1>",
    ]
    for section, records in sections:
        pieces.append(f"<h2>{html.escape(section)}</h2>")
        if not records:
            pieces.append("<p>無資料。</p>")
            continue
        keys = list(dict.fromkeys(key for record in records for key in record))
        pieces.append("<table><thead><tr>")
        pieces.extend(f"<th>{html.escape(str(key))}</th>" for key in keys)
        pieces.append("</tr></thead><tbody>")
        for record in records:
            pieces.append("<tr>")
            pieces.extend(f"<td>{html.escape(_text(record.get(key)))}</td>" for key in keys)
            pieces.append("</tr>")
        pieces.append("</tbody></table>")
    pieces.append('<h2>圖表</h2><p id="plot-status">圖表需要網路載入 Plotly；離線時請參閱本報告的數值表格與摘要。</p><div id="plot"></div>')
    payload = run.summary.plotly_payload if run.summary else {}
    if payload.get("traces"):
        try:
            encoded = json.dumps(_safe_plot(payload), ensure_ascii=False, allow_nan=False)
        except ValueError as exc:
            pieces.append(f"<p>圖表未顯示：{html.escape(str(exc))} 請參閱數值表格與摘要。</p>")
        else:
            encoded = encoded.replace("<", "\\u003c").replace(">", "\\u003e").replace("&", "\\u0026")
            encoded = encoded.replace("\u2028", "\\u2028").replace("\u2029", "\\u2029")
            pieces.append('<script src="https://cdn.plot.ly/plotly-2.35.2.min.js"></script>')
            pieces.append(f'<script type="application/json" id="plot-data">{encoded}</script>')
            pieces.append(
                '<script>if(typeof Plotly!=="undefined"){'
                'const p=JSON.parse(document.getElementById("plot-data").textContent);'
                'Plotly.newPlot("plot",p.traces,p.layout||{}, {responsive:true})'
                '.then(()=>{document.getElementById("plot-status").textContent="圖表來自已保存的分析快照。";})'
                '.catch(()=>{document.getElementById("plot-status").textContent="圖表無法顯示；請參閱數值表格與摘要。";});}'
                '</script>'
            )
    else:
        pieces.append("<p>此版本沒有已保存的圖表資料。</p>")
    pieces.append("</body></html>")
    return "".join(pieces)
