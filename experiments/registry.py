"""
九大實驗卡帶統一註冊表 (experiments/registry.py)

首頁與共用七頁籤網站外殼 (`web/`) 皆透過此註冊表讀取實驗卡帶，
因此各組員在各自的 `experiments/exp0X_*/plugin.py` 開發時，完全不需要改動網站路由！
"""

from __future__ import annotations

from contracts.base_experiment import BaseExperimentPlugin
from experiments.exp01_bradford import Exp01BradfordPlugin
from experiments.exp02_enzyme_kinetics import Exp02EnzymeKineticsPlugin
from experiments.exp03_ph_temp import Exp03PhTempPlugin
from experiments.exp04_elisa import Exp04ElisaPlugin
from experiments.exp05_pcr_gel import Exp05PcrGelPlugin
from experiments.exp06_western_blot import Exp06WesternBlotPlugin
from experiments.exp07_qpcr import Exp07QpcrPlugin
from experiments.exp08_growth_curve import Exp08GrowthCurvePlugin
from experiments.exp09_purification import Exp09PurificationPlugin

_PLUGINS: list[BaseExperimentPlugin] = [
    Exp01BradfordPlugin(),
    Exp02EnzymeKineticsPlugin(),
    Exp03PhTempPlugin(),
    Exp04ElisaPlugin(),
    Exp05PcrGelPlugin(),
    Exp06WesternBlotPlugin(),
    Exp07QpcrPlugin(),
    Exp08GrowthCurvePlugin(),
    Exp09PurificationPlugin(),
]

PLUGIN_MAP: dict[str, BaseExperimentPlugin] = {p.exp_id: p for p in _PLUGINS}


def list_all_experiments() -> list[BaseExperimentPlugin]:
    return list(_PLUGINS)


def get_experiment(exp_id: str) -> BaseExperimentPlugin | None:
    return PLUGIN_MAP.get(exp_id)
