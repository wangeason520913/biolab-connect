from __future__ import annotations

import json
from copy import deepcopy
from dataclasses import replace
from pathlib import Path

import pytest

from core.ingest.parser import load_observations_from_csv
from experiments.exp01_bradford import Exp01BradfordPlugin


FIXTURES = Path(__file__).resolve().parents[1] / "fixtures"


@pytest.fixture
def plugin():
    return Exp01BradfordPlugin()


def fixture(plugin, filename):
    metadata, _ = plugin.load_demo_dataset()
    return metadata, load_observations_from_csv(FIXTURES / filename)


def codes(summary):
    return {flag.code for flag in summary.quality_flags}


def test_normal_fixture_and_model_is_computed(plugin):
    metadata, rows = fixture(plugin, "bradford_normal.csv")
    summary = plugin.analyze(rows, metadata)
    assert summary.status == "ok"
    assert summary.result_table[0]["sample_conc_mg_ml"] == pytest.approx(0.5)
    assert summary.result_table[0]["stock_conc_mg_ml"] == pytest.approx(2.5)
    assert "2.50 mg/mL" in summary.three_sentences.what_calculated
    assert summary.metrics["slope"] == pytest.approx(0.8)
    assert summary.metrics["intercept"] == pytest.approx(0)
    assert summary.metrics["r_squared"] == pytest.approx(1)
    assert len(summary.metrics["residuals"]) == 5
    assert summary.metrics["repeatability"][0]["raw_signal_sd"] is None
    json.dumps(summary.to_dict(), allow_nan=False)


def test_linear_fit_uses_all_standards_and_nonzero_intercept(plugin):
    metadata, rows = fixture(plugin, "bradford_normal.csv")
    rows = [replace(row, value=0.05 + 0.03 + 1.1 * row.known_conc)
            if row.sample_role == "standard" else
            replace(row, value=0.05 + 0.03 + 1.1 * 0.75)
            if row.sample_role == "unknown" else row for row in rows]
    summary = plugin.analyze(rows, metadata)
    assert summary.status == "ok"
    assert summary.metrics["slope"] == pytest.approx(1.1)
    assert summary.metrics["intercept"] == pytest.approx(0.03)
    assert summary.result_table[0]["stock_conc_mg_ml"] == pytest.approx(3.75)


def test_missing_dilution_keeps_sample_but_not_stock(plugin):
    metadata, rows = fixture(plugin, "bradford_missing_dilution.csv")
    summary = plugin.analyze(rows, metadata)
    assert summary.status == "needs_info"
    assert "dilution_factor" in summary.missing_fields
    assert "MISSING_DILUTION" in codes(summary)
    assert summary.result_table[0]["sample_conc_mg_ml"] == pytest.approx(0.5)
    assert summary.result_table[0]["stock_conc_mg_ml"] is None
    assert "已確認空白組均值與稀釋倍數" not in summary.three_sentences.based_on_what


@pytest.mark.parametrize("scale", [1.0, 1e-14])
def test_outlier_retained_and_traceable_on_both_figures(plugin, scale):
    metadata, original = fixture(plugin, "bradford_outlier.csv")
    rows = [replace(row, value=row.value * scale) for row in original]
    snapshot = [row.to_dict() for row in rows]
    summary = plugin.analyze(rows, metadata)
    assert [row.to_dict() for row in rows] == snapshot
    assert summary.status == "needs_info"
    assert any(flag.code == "OUTLIER_RETAINED" and flag.sample_id == "STD-2"
               for flag in summary.quality_flags)
    assert summary.result_table[0]["sample_conc_mg_ml"] is None
    main = summary.plotly_payload["traces"]
    residual = summary.plotly_payload["figures"][0]["traces"]
    for traces in (main, residual):
        flagged = next(trace for trace in traces if trace["name"] == "偏離點（保留）")
        assert flagged["marker"]["symbol"] == "circle-open"
        assert flagged["marker"]["line"]["color"] == "#c62828"
        indices = flagged["customdata"][0]["row_indices"]
        assert len(indices) == 1
        assert rows[indices[0]].known_conc == 0.4
        assert rows[indices[0]].value == pytest.approx(0.20 * scale)
    fit = next(trace for trace in main if trace["mode"] == "lines")
    assert "customdata" not in fit


def test_plot_mapping_survives_reordering(plugin):
    metadata, rows = fixture(plugin, "bradford_normal.csv")
    rows = list(reversed(rows))
    summary = plugin.analyze(rows, metadata)
    standard_trace = next(trace for trace in summary.plotly_payload["traces"]
                          if trace["name"] == "標準觀測")
    assert standard_trace["y"] == [rows[item["row_indices"][0]].value
                                   for item in standard_trace["customdata"]]
    residuals_by_index = {item["row_index"]: item["residual"] for item in summary.metrics["residuals"]}
    residual_trace = summary.plotly_payload["figures"][0]["traces"][0]
    for x, y, item in zip(residual_trace["x"], residual_trace["y"], residual_trace["customdata"]):
        index = item["row_indices"][0]
        assert x == rows[index].known_conc
        assert y == residuals_by_index[index]
    for figure in [summary.plotly_payload, *summary.plotly_payload["figures"]]:
        for trace in figure["traces"]:
            for label, custom in zip(trace.get("text", []), trace.get("customdata", [])):
                assert len(custom["row_indices"]) == 1
                assert rows[custom["row_indices"][0]].sample_id == label


@pytest.mark.parametrize("removed, code", [
    ("blank", "MISSING_BLANK"),
    ("standard", "MISSING_STANDARDS"),
])
def test_missing_inputs_do_not_invent_values(plugin, removed, code):
    metadata, rows = fixture(plugin, "bradford_normal.csv")
    summary = plugin.analyze([row for row in rows if row.sample_role != removed], metadata)
    assert summary.status == "needs_info"
    assert code in codes(summary)
    assert summary.result_table[0]["sample_conc_mg_ml"] is None
    assert summary.result_table[0]["stock_conc_mg_ml"] is None


def test_unconfirmed_concentration_unit_blocks_calculation(plugin):
    metadata, rows = fixture(plugin, "bradford_normal.csv")
    metadata = replace(metadata, conditions={k: v for k, v in metadata.conditions.items()
                                             if k != "concentration_unit"})
    summary = plugin.analyze(rows, metadata)
    assert summary.status == "needs_info"
    assert "concentration_unit" in summary.missing_fields
    assert summary.result_table[0]["sample_conc_mg_ml"] is None
    assert summary.result_table[0]["stock_conc_mg_ml"] is None


@pytest.mark.parametrize("version,assay,code", [
    ("Bradford", "BCA", "METHOD_MISMATCH"),
    ("BCA (規格預留)", "BCA", "METHOD_UNSUPPORTED"),
])
def test_method_restrictions_block_concentrations(plugin, version, assay, code):
    metadata, rows = fixture(plugin, "bradford_normal.csv")
    metadata = replace(metadata, method_version=version, conditions={**metadata.conditions, "assay_method": assay})
    summary = plugin.analyze(rows, metadata)
    assert summary.status == "error"
    assert code in codes(summary)
    assert summary.result_table[0]["stock_conc_mg_ml"] is None
    assert not summary.plotly_payload["traces"]
    assert "沒有可用模型" in summary.three_sentences.what_cannot_claim
    if assay == "BCA" and version.startswith("BCA"):
        assert "BCA" in summary.three_sentences.based_on_what
        assert "未套用 Bradford 模型" in summary.three_sentences.based_on_what


@pytest.mark.parametrize("value", [float("nan"), float("inf"), None])
def test_invalid_signal_is_explicit_and_json_safe(plugin, value):
    metadata, rows = fixture(plugin, "bradford_normal.csv")
    rows[-1] = replace(rows[-1], value=value)
    summary = plugin.analyze(rows, metadata)
    assert summary.status == "error"
    assert "INVALID_VALUE" in codes(summary)
    assert summary.result_table[0]["raw_od"] is None
    json.dumps(summary.to_dict(), allow_nan=False)


def test_inconsistent_units_and_out_of_range_are_not_estimated(plugin):
    metadata, rows = fixture(plugin, "bradford_normal.csv")
    mixed = list(rows)
    mixed[-1] = replace(mixed[-1], unit="other")
    summary = plugin.analyze(mixed, metadata)
    assert summary.status == "error"
    assert "INCONSISTENT_UNIT" in codes(summary)
    assert summary.result_table[0]["stock_conc_mg_ml"] is None
    outside = list(rows)
    outside[-1] = replace(outside[-1], value=10.0)
    summary = plugin.analyze(outside, metadata)
    assert summary.status == "needs_info"
    assert "OUT_OF_RANGE" in codes(summary)
    assert summary.result_table[0]["sample_conc_mg_ml"] is None


def test_per_row_concentration_units_cannot_silently_disagree(plugin):
    metadata, rows = fixture(plugin, "bradford_normal.csv")
    rows[1] = replace(rows[1], extra={"concentration_unit": "ug/mL"})
    summary = plugin.analyze(rows, metadata)
    assert summary.status == "error"
    assert "INCONSISTENT_CONCENTRATION_UNIT" in codes(summary)
    assert summary.result_table[0]["sample_conc_mg_ml"] is None


def test_technical_repeats_are_not_biological_replicates(plugin):
    metadata, rows = fixture(plugin, "bradford_normal.csv")
    rows.append(replace(rows[-1], technical_repeat_id="T2", value=0.47, well_pos="B2"))
    summary = plugin.analyze(rows, metadata)
    info = summary.metrics["repeatability"][0]
    assert info["technical_observations"] == 2
    assert info["biological_n"] == 1
    assert info["raw_signal_sd"] == pytest.approx(0.02 / (2 ** 0.5))
    rows[-1] = replace(rows[-1], technical_repeat_id="T1")
    summary = plugin.analyze(rows, metadata)
    assert "DUPLICATE_REPEAT_ID" in codes(summary)
    assert summary.metrics["repeatability"][0]["raw_signal_sd"] is None


def test_distinct_biological_repeats_are_counted_separately(plugin):
    metadata, rows = fixture(plugin, "bradford_normal.csv")
    rows.append(replace(rows[-1], biological_repeat_id="U2", well_pos="B2"))
    summary = plugin.analyze(rows, metadata)
    assert len(summary.result_table) == 2
    assert all(item["biological_n"] == 2 for item in summary.metrics["repeatability"])
    assert all(item["raw_signal_sd"] is None for item in summary.metrics["repeatability"])


@pytest.mark.parametrize("reverse", [False, True])
def test_multiple_samples_partial_results_and_precise_plot_mapping(plugin, reverse):
    metadata, rows = fixture(plugin, "bradford_normal.csv")
    rows.extend([
        replace(rows[-1], biological_repeat_id="U2", dilution_factor=None, well_pos="B2"),
        replace(rows[-1], sample_id="UNK-2", biological_repeat_id="U1", value=0.37, well_pos="B3"),
    ])
    if reverse:
        rows.reverse()
    before_rows, before_meta = deepcopy(rows), deepcopy(metadata)
    summary = plugin.analyze(rows, metadata)
    assert rows == before_rows and metadata == before_meta
    assert summary.status == "needs_info"
    assert {(row["sample_id"], row["biological_repeat_id"], row["stock_conc_mg_ml"])
            for row in summary.result_table} == {("UNK-1", "U1", 2.5), ("UNK-1", "U2", None), ("UNK-2", "U1", 2.0)}
    calculated = summary.three_sentences.what_calculated
    assert "共 3 個樣本識別組" in calculated
    assert "3 組所有觀測可提供樣本濃度" in calculated
    assert "2 組可提供原液濃度" in calculated
    assert "1 組仍待補充或核對" in calculated
    assert "結果表" in calculated and "非獨立樣本數" in calculated
    fitted = next(trace for trace in summary.plotly_payload["traces"] if trace["name"] == "全部標準點線性擬合")
    assert fitted["hoverinfo"] == "skip" and "customdata" not in fitted
    assert summary.plotly_payload["traces"].index(fitted) < next(
        index for index, trace in enumerate(summary.plotly_payload["traces"]) if trace["name"] == "標準觀測")
    trace = next(trace for trace in summary.plotly_payload["traces"] if trace["name"] == "未知樣本")
    results_by_index = dict(zip((index for index, row in enumerate(rows) if row.sample_role == "unknown"),
                                summary.result_table))
    for x, y, point in zip(trace["x"], trace["y"], trace["customdata"]):
        index = point["row_indices"][0]
        result = results_by_index[index]
        assert y == rows[index].value == result["raw_od"]
        assert x == pytest.approx(result["sample_conc_mg_ml"])
        assert (rows[index].sample_id, rows[index].biological_repeat_id) == (
            result["sample_id"], result["biological_repeat_id"])


def test_summary_counts_group_with_partially_missing_technical_repeat(plugin):
    metadata, rows = fixture(plugin, "bradford_normal.csv")
    rows.append(replace(rows[-1], technical_repeat_id="T2", dilution_factor=None, well_pos="B2"))
    summary = plugin.analyze(rows, metadata)
    assert summary.result_table[0]["stock_conc_mg_ml"] == 2.5
    assert summary.result_table[1]["stock_conc_mg_ml"] is None
    assert "共 1 個樣本識別組" in summary.three_sentences.what_calculated
    assert "0 組可提供原液濃度" in summary.three_sentences.what_calculated
    assert "1 組仍待補充或核對" in summary.three_sentences.what_calculated


def test_summary_does_not_count_unidentified_sample_as_a_group(plugin):
    metadata, rows = fixture(plugin, "bradford_normal.csv")
    rows[-1] = replace(rows[-1], biological_repeat_id="")
    summary = plugin.analyze(rows, metadata)
    assert summary.status == "needs_info"
    assert "共 0 個樣本識別組" in summary.three_sentences.what_calculated
    assert "另有 1 筆未知觀測缺少完整識別，未計入組數" in summary.three_sentences.what_calculated


def test_missing_or_unsupported_unknown_role_is_explicit(plugin):
    metadata, rows = fixture(plugin, "bradford_normal.csv")
    without_unknowns = plugin.analyze([row for row in rows if row.sample_role != "unknown"], metadata)
    assert without_unknowns.status == "needs_info"
    assert "MISSING_UNKNOWN" in codes(without_unknowns)
    assert "共 0 個樣本識別組" in without_unknowns.three_sentences.what_calculated
    rows[-1] = replace(rows[-1], sample_role="positive_ctrl")
    unsupported = plugin.analyze(rows, metadata)
    assert unsupported.status == "error"
    assert "UNSUPPORTED_ROLE" in codes(unsupported)
    assert not unsupported.result_table


@pytest.mark.parametrize("factor", [0.0, -1.0, float("nan")])
def test_invalid_dilution_is_not_used(plugin, factor):
    metadata, rows = fixture(plugin, "bradford_normal.csv")
    rows[-1] = replace(rows[-1], dilution_factor=factor)
    summary = plugin.analyze(rows, metadata)
    assert summary.status == "error"
    assert "INVALID_DILUTION" in codes(summary)
    assert summary.result_table[0]["stock_conc_mg_ml"] is None
    json.dumps(summary.to_dict(), allow_nan=False)


def test_insufficient_levels_and_flat_model_are_not_used(plugin):
    metadata, rows = fixture(plugin, "bradford_normal.csv")
    too_few = [row for row in rows
               if row.sample_role != "standard" or row.known_conc in (0, 0.8)]
    summary = plugin.analyze(too_few, metadata)
    assert "INSUFFICIENT_STANDARDS" in codes(summary)
    assert summary.result_table[0]["stock_conc_mg_ml"] is None
    flat = [replace(row, value=0.25) if row.sample_role == "standard" else row for row in rows]
    summary = plugin.analyze(flat, metadata)
    assert summary.status == "error"
    assert "MODEL_INVALID" in codes(summary)
    assert summary.result_table[0]["stock_conc_mg_ml"] is None


def test_small_standard_set_cannot_claim_outlier_check(plugin):
    metadata, rows = fixture(plugin, "bradford_normal.csv")
    rows = [row for row in rows if row.sample_role != "standard" or row.known_conc in (0, 0.4, 0.8)]
    summary = plugin.analyze(rows, metadata)
    assert "OUTLIER_CHECK_INSUFFICIENT" in codes(summary)
    assert "OUTLIER_RETAINED" not in codes(summary)
    assert not summary.metrics["outlier_check"]["performed"]
    assert "偏離點檢查未能執行" in summary.three_sentences.based_on_what
    full = plugin.analyze(fixture(plugin, "bradford_normal.csv")[1], metadata)
    assert full.metrics["outlier_check"]["performed"]
    assert "偏離點檢查已執行且未發現旗標" in full.three_sentences.based_on_what


def test_correlated_standard_repeats_are_not_treated_as_independent(plugin):
    metadata, rows = fixture(plugin, "bradford_normal.csv")
    rows = [replace(row, biological_repeat_id="same-standard")
            if row.sample_role == "standard" else row for row in rows]
    summary = plugin.analyze(rows, metadata)
    assert "OUTLIER_CHECK_INSUFFICIENT" in codes(summary)
    assert not summary.metrics["outlier_check"]["performed"]


def test_small_concentration_range_does_not_permit_extrapolation(plugin):
    metadata, rows = fixture(plugin, "bradford_normal.csv")
    rows = [replace(row, known_conc=row.known_conc * 1e-14)
            if row.sample_role == "standard" else row for row in rows]
    rows[-1] = replace(rows[-1], value=0.85)
    summary = plugin.analyze(rows, metadata)
    assert "OUT_OF_RANGE" in codes(summary)
    assert summary.result_table[0]["sample_conc_mg_ml"] is None


def test_small_valid_concentrations_are_not_rounded_to_zero(plugin):
    metadata, rows = fixture(plugin, "bradford_normal.csv")
    rows = [replace(row, known_conc=row.known_conc * 1e-14)
            if row.sample_role == "standard" else row for row in rows]
    summary = plugin.analyze(rows, metadata)
    assert summary.status == "ok"
    assert summary.result_table[0]["sample_conc_mg_ml"] > 0
    assert summary.result_table[0]["stock_conc_mg_ml"] > 0
    assert "0.00 mg/mL" not in summary.three_sentences.what_calculated


def test_diagnostic_questions_have_single_yes_no_prompts(plugin):
    rules = plugin.get_diagnostic_rules()
    assert 6 <= len(rules) <= 10
    assert len({rule["question_id"] for rule in rules}) == len(rules)
    assert all(rule["prompt"].count("？") == 1 and rule["causes"] for rule in rules)
