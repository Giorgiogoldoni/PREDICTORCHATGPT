import importlib.util
from pathlib import Path

import numpy as np
import pandas as pd

MODULE_PATH = Path(__file__).resolve().parents[1] / "scripts" / "backtest_kama_cloud_50_50.py"
SPEC = importlib.util.spec_from_file_location("backtest_kama_cloud_50_50", MODULE_PATH)
MODULE = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(MODULE)
build_signals, simulate = MODULE.build_signals, MODULE.simulate


def test_strategy_executes_two_tranches_and_has_no_fixed_horizon():
    dates = pd.bdate_range("2024-01-01", periods=12)
    signals = pd.DataFrame({
        "open": np.arange(100, 112, dtype=float),
        "close": np.arange(101, 113, dtype=float),
        "colour": [-1, -1, -1, -1, -1, 1, 1, 1, 1, 1, -1, -1],
        "contraction": [False, False, True, False, False, False, False, True, False, False, False, False],
        "transition_green": [False, False, False, False, False, True, False, False, False, False, False, False],
        "transition_red": [False, False, False, False, False, False, False, False, False, False, True, False],
    }, index=dates)
    events, stats = simulate(signals, "TEST", cost_bps=10)
    assert list(events.reason) == [
        "red_cloud_contraction_buy_50",
        "green_confirmation_buy_50",
        "green_cloud_contraction_sell_50",
        "red_confirmation_exit_remaining",
    ]
    assert list(events.new_position) == [0.5, 1.0, 0.5, 0.0]
    assert stats["transactions"] == 4


def test_build_signals_is_causal_to_current_close():
    dates = pd.bdate_range("2022-01-01", periods=420)
    close = 100 * np.exp(np.arange(420) * 0.0004 + 0.03 * np.sin(np.arange(420) / 17))
    frame = pd.DataFrame({
        "Open": close * 0.999, "High": close * 1.01,
        "Low": close * 0.99, "Close": close,
    }, index=dates)
    base = build_signals(frame)
    changed = frame.copy()
    changed.iloc[-1, changed.columns.get_loc("Close")] *= 1.4
    changed.iloc[-1, changed.columns.get_loc("Open")] *= 1.4
    altered = build_signals(changed)
    pd.testing.assert_frame_equal(base.iloc[:-1], altered.iloc[:-1])
