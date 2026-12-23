import importlib.util
from pathlib import Path

import pandas as pd

MODULE_PATH = Path(__file__).resolve().parents[1] / "scripts" / "audit_kama_cloud_exit_variants.py"
SPEC = importlib.util.spec_from_file_location("kama_cloud_exit_audit", MODULE_PATH)
MODULE = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(MODULE)


def sample_signals():
    dates = pd.bdate_range("2026-01-01", periods=12)
    return pd.DataFrame({
        "open": [100.0] * 12,
        "close": [100.0] * 12,
        "width": [0.20] * 12,
        "colour": [-1, -1, -1, -1, 1, 1, 1, 1, 1, -1, -1, -1],
        "first_narrow": [False, False, True, False, False, False, True, False, True, False, False, False],
        "narrowing": [False, False, True, True, False, False, True, False, True, False, False, False],
        "green_transition": [False, False, False, False, True, False, False, False, False, False, False, False],
        "red_transition": [False, False, False, False, False, False, False, False, False, True, False, False],
        "slope_center_5": [0.0] * 6 + [-0.001, -0.001, -0.001, 0.0, 0.0, 0.0],
        "accel_center_5": [0.0] * 6 + [-0.0001, -0.0001, -0.0001, 0.0, 0.0, 0.0],
    }, index=dates)


def test_exit_variants_keep_entries_fixed_and_change_only_green_sales():
    signals = sample_signals()
    expected = {
        "A_sell_50pp": [0.25, 0.50, 1.00, 0.50, 0.00],
        "B_sell_25pp_twice": [0.25, 0.50, 1.00, 0.75, 0.50, 0.00],
        "C_red_only": [0.25, 0.50, 1.00, 0.00],
        "D_slope_accel_confirm": [0.25, 0.50, 1.00, 0.50, 0.00],
    }
    for variant, positions in expected.items():
        stats, events = MODULE.simulate(signals, "TEST", variant)
        assert list(events.new_position) == positions
        assert stats["transactions"] == len(positions)


def test_variant_d_requires_both_slope_and_acceleration_confirmation():
    signals = sample_signals()
    signals.loc[signals.index[6], "accel_center_5"] = 0.0
    signals.loc[signals.index[8], "accel_center_5"] = 0.0
    _, events = MODULE.simulate(signals, "TEST", "D_slope_accel_confirm")
    assert "green_contraction_slope_accel_confirmed" not in list(events.reason)
    assert list(events.reason) == [
        "red_entry_tranche_1", "red_entry_tranche_2",
        "entry_green_add_50", "red_confirmation_exit",
    ]


def test_buy_and_hold_matches_full_investment_return_path():
    dates = pd.bdate_range("2025-01-01", periods=8)
    close = pd.Series([100, 101, 99, 102, 103, 104, 102, 106], index=dates)
    frame = pd.DataFrame({"Open": close * 0.999, "Close": close}, index=dates)
    result = MODULE.buy_and_hold(frame, "TEST", "BUY_AND_HOLD")
    expected = close.iloc[7] / close.iloc[2] - 1
    assert abs(result["total_return"] - expected) < 1e-12


def test_entry_signal_engine_is_identical_to_production_elastic_20():
    import importlib.util
    import numpy as np

    production_path = Path(__file__).resolve().parents[1] / "scripts" / "backtest_kama_cloud_red_contraction_tranches.py"
    production_spec = importlib.util.spec_from_file_location("production_elastic_20", production_path)
    production = importlib.util.module_from_spec(production_spec)
    production_spec.loader.exec_module(production)

    dates = pd.bdate_range("2020-01-01", periods=400)
    close = pd.Series(100 * np.exp(np.cumsum(np.sin(np.arange(400) / 17) * 0.002 + 0.0002)), index=dates)
    frame = pd.DataFrame({
        "Open": close * 0.999,
        "High": close * 1.01,
        "Low": close * 0.99,
        "Close": close,
    }, index=dates)
    production_signals = production.build_signals(frame)
    audit_signals = MODULE.build_signals(frame)
    for column in ("width", "colour", "first_narrow", "narrowing", "green_transition", "red_transition"):
        pd.testing.assert_series_equal(production_signals[column], audit_signals[column], check_names=False)


def test_max_drawdown_includes_initial_cash_peak():
    signals = sample_signals()
    signals.loc[signals.index[3], "close"] = 90.0
    stats, _ = MODULE.simulate(signals, "TEST", "C_red_only")
    assert stats["max_drawdown"] <= -0.0249


def test_current_production_exit_only_sells_at_full_position():
    signals = sample_signals()
    signals.loc[signals.index[3], "narrowing"] = False
    stats, events = MODULE.simulate(signals, "TEST", "E_current_production")
    assert list(events.new_position) == [0.25, 0.75, 0.0]
    assert "production_green_contraction_sell_50pp_at_full_position" not in list(events.reason)
    assert stats["transactions"] == 3
