import numpy as np
import pandas as pd

from predictorchatgpt.candles import normalize_adjusted_ohlcv, heikin_ashi, tillson_t3, ha_t3_state
from predictorchatgpt.ha_t3_regime import latest_ha_t3_signals


def sample_ohlc(n=80):
    dates = pd.bdate_range("2025-01-01", periods=n)
    close = pd.Series(np.linspace(100, 130, n) + np.sin(np.arange(n)) * .2, index=dates)
    return pd.DataFrame({"Open": close.shift(1).fillna(close.iloc[0]),
                         "High": close + .5, "Low": close - .5, "Close": close}, index=dates)


def test_normalize_adjusted_ohlcv_flattens_yfinance_multiindex():
    raw = sample_ohlc(5)
    raw.columns = pd.MultiIndex.from_product([raw.columns, ["TEST"]])
    got = normalize_adjusted_ohlcv(raw)
    assert {"Open", "High", "Low", "Close"}.issubset(got.columns)
    assert len(got) == 5


def test_heikin_ashi_uses_recursive_open_and_ohlc_envelope():
    raw = sample_ohlc()
    ha = heikin_ashi(raw)
    assert np.isclose(ha["close"].iloc[0], raw.iloc[0][["Open","High","Low","Close"]].mean())
    assert np.isclose(ha["open"].iloc[1], (ha["open"].iloc[0] + ha["close"].iloc[0]) / 2)
    assert (ha["high"] >= ha[["open","close"]].max(axis=1)).all()
    assert (ha["low"] <= ha[["open","close"]].min(axis=1)).all()


def test_invalid_ohlc_bars_are_skipped_and_latest_origin_is_valid_bar():
    raw = sample_ohlc()
    bad_date = raw.index[-1]
    raw.loc[bad_date, "Low"] = -1.0
    ha = heikin_ashi(raw)
    assert bad_date not in ha.index
    assert len(ha) == len(raw) - 1
    rows = latest_ha_t3_signals(raw, "TEST.MI", "XX", "equity")
    assert len(rows) == 2
    assert rows[0]["origin_date"] == raw.index[-2].date().isoformat()


def test_t3_finite_and_causal():
    raw = sample_ohlc()
    ha = heikin_ashi(raw)
    base = tillson_t3(ha["close"], length=5)
    changed = raw.copy()
    changed.iloc[-1, changed.columns.get_loc("Close")] *= 1.2
    altered = tillson_t3(heikin_ashi(changed)["close"], length=5)
    assert np.isfinite(base).all()
    assert np.allclose(base.iloc[:-1], altered.iloc[:-1])


def test_ha_t3_signal_has_two_horizons_and_fixed_model_version():
    raw = sample_ohlc()
    rows = latest_ha_t3_signals(raw, "TEST.MI", "XX", "equity")
    assert [r["horizon"] for r in rows] == [10, 20]
    assert all(r["model"] == "heikin_ashi_t3_regime" for r in rows)
    assert rows[0]["state"] in (-1, 0, 1)
