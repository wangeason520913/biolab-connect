"""
前置開工基底包驗證測試 (tests/test_contracts_and_skeleton.py)

同時支援 `pytest` 與 Python 內建 `python -m unittest discover -s tests`！
確保 4 台電腦拉下專案後：
1. 九大實驗卡帶皆符合 BaseExperimentPlugin 與 AnalysisSummary 契約
2. 04 節 Bradford 黃金合成數據能跑通基本流程（2.50 mg/mL 預覽與漏填稀釋防呆）
3. 四態可比較性引擎、共用配液核心算式、二合一離線 AI 小助手皆運作正常
4. Flask 網站首頁、九個實驗七頁籤路由與 AI 小助手 API 皆回傳 HTTP 200
"""

from __future__ import annotations

import os
import unittest
from pathlib import Path
from unittest.mock import patch

from contracts.schemas import AnalysisSummary, RunMetadata
from core.ai_assistant.engine import build_assistant_response
from core.comparability.engine import check_comparability
from core.ingest.parser import load_observations_from_csv
from core.prep.calculator import calculate_dilution, calculate_pcr_master_mix
from experiments.registry import get_experiment, list_all_experiments
from web.app import create_app

ROOT_DIR = Path(__file__).resolve().parent.parent
FIXTURES_DIR = ROOT_DIR / "fixtures"


class TestContractsAndSkeleton(unittest.TestCase):
    def test_all_nine_experiment_cartridges_registered(self):
        plugins = list_all_experiments()
        self.assertEqual(len(plugins), 9)
        for idx, p in enumerate(plugins, start=1):
            self.assertEqual(p.card_number, idx)
            meta, rows = p.load_demo_dataset()
            summary = p.analyze(rows, meta)
            self.assertIsInstance(summary, AnalysisSummary)
            self.assertIn("traces", summary.plotly_payload)

    def test_bradford_golden_fixtures_contract(self):
        plugin = get_experiment("exp01_bradford")
        self.assertIsNotNone(plugin)
        assert plugin is not None

        # 1. 04 節標準合成案例 -> 原液 2.50 mg/mL
        meta, rows = plugin.load_demo_dataset()
        summary = plugin.analyze(rows, meta)
        self.assertEqual(summary.status, "ok")
        self.assertEqual(summary.result_table[0]["stock_conc_mg_ml"], 2.50)

        # 2. 18 節漏填稀釋倍數案例 -> 不硬算原液並給旗標
        nodil_rows = load_observations_from_csv(FIXTURES_DIR / "bradford_missing_dilution.csv")
        nodil_summary = plugin.analyze(nodil_rows, meta)
        self.assertEqual(nodil_summary.status, "needs_info")
        self.assertIn("dilution_factor", nodil_summary.missing_fields)
        self.assertIsNone(nodil_summary.result_table[0]["stock_conc_mg_ml"])

    def test_comparability_four_states(self):
        plugin = get_experiment("exp01_bradford")
        assert plugin is not None
        keys = plugin.get_comparability_keys()

        run_a = RunMetadata("A", "exp01_bradford", "生化", "GA", "Bradford", {"wavelength_nm": 595, "standard_protein": "BSA", "reagent_batch": "L1"})
        run_a2 = RunMetadata("A2", "exp01_bradford", "生化", "GA2", "Bradford", {"wavelength_nm": 595, "standard_protein": "BSA", "reagent_batch": "L1"})
        run_b = RunMetadata("B", "exp01_bradford", "生化", "GB", "Bradford", {"wavelength_nm": 595, "standard_protein": "IgG", "reagent_batch": "L1"})
        run_c = RunMetadata("C", "exp01_bradford", "生化", "GC", "BCA", {"wavelength_nm": 562, "standard_protein": "BSA", "reagent_batch": "L2"})
        run_missing = RunMetadata("M", "exp01_bradford", "生化", "GM", "Bradford", {"wavelength_nm": None, "standard_protein": "BSA"})

        self.assertEqual(check_comparability(run_a, run_a2, keys).state, "comparable")
        self.assertEqual(check_comparability(run_a, run_b, keys).state, "stratified")
        self.assertEqual(check_comparability(run_a, run_c, keys).state, "incomparable")
        self.assertEqual(check_comparability(run_a, run_missing, keys).state, "insufficient_info")

    def test_shared_prep_calculator(self):
        dil = calculate_dilution(stock_conc=10.0, target_conc=2.0, final_volume=5.0)
        self.assertEqual(dil.take_stock_volume, 1.0)
        self.assertEqual(dil.add_solvent_volume, 4.0)

        pcr = calculate_pcr_master_mix(reaction_count=8)
        self.assertEqual(pcr.reaction_count, 8)
        self.assertEqual(len(pcr.shared_components), 4)

    def test_two_in_one_ai_assistant_offline_fallback(self):
        plugin = get_experiment("exp01_bradford")
        assert plugin is not None
        meta, rows = plugin.load_demo_dataset()
        summary = plugin.analyze(rows, meta)

        env_clean = {k: v for k, v in os.environ.items() if k != "GEMINI_API_KEY"}
        with patch.dict(os.environ, env_clean, clear=True):
            resp = build_assistant_response(
                summary=summary,
                diagnostic_rules=plugin.get_diagnostic_rules(),
                user_message="為什麼偏離點不能直接刪掉？",
            )
            self.assertEqual(resp.mode, "offline_rules")
            self.assertIn("離線規則提示", resp.chat_reply)
            self.assertIsNotNone(resp.next_question)

    def test_flask_web_shell_routes(self):
        app = create_app()
        client = app.test_client()

        self.assertEqual(client.get("/").status_code, 200)
        for p in list_all_experiments():
            res = client.get(f"/experiment/{p.exp_id}")
            self.assertEqual(res.status_code, 200)

        self.assertEqual(client.get("/prep").status_code, 200)
        api_res = client.post(
            "/api/assistant",
            json={"exp_id": "exp01_bradford", "selected_answer": "不知道"},
        )
        self.assertEqual(api_res.status_code, 200)
        self.assertIn("chat_reply", api_res.get_json())


if __name__ == "__main__":
    unittest.main()
