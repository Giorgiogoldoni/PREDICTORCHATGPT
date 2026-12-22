import importlib.util
from pathlib import Path

import pandas as pd

MODULE_PATH = Path(__file__).resolve().parents[1] / "scripts" / "backtest_kama_cloud_red_contraction_tranches.py"
SPEC = importlib.util.spec_from_file_location("kama_cloud_elastic", MODULE_PATH)
MODULE = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(MODULE)


def test_elastic_two_tranche_entry_pauses_on_expansion_and_completes_on_green():
    dates = pd.bdate_range("2025-01-01", periods=9)
    signals = pd.DataFrame({
        "open": [100.0] * 9,
        "close": [100.0] * 9,
        "width": [0.20, 0.19, 0.18, 0.19, 0.17, 0.16, 0.15, 0.14, 0.13],
        "colour": [-1, -1, -1, -1, -1, 1, 1, -1, -1],
        "first_narrow": [False, False, True, False, True, False, True, False, False],
        "narrowing": [False, False, True, False, True, True, True, True, True],
        "green_transition": [False, False, False, False, False, True, False, False, False],
        "red_transition": [False, False, False, False, False, False, False, True, False],
    }, index=dates)

    stats, events = MODULE.simulate(signals, "TEST", 2)

    assert list(events.reason) == [
        "red_contraction_tranche_1_of_2",
        "red_contraction_tranche_2_of_2",
        "green_confirmation_to_100",
        "green_contraction_sell_50",
        "red_confirmation_exit",
    ]
    assert list(events.new_position) == [0.25, 0.5, 1.0, 0.5, 0.0]
    assert stats["transactions"] == 5
