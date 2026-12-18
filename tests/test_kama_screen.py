import numpy as np
import pandas as pd

from scripts.screen_kama_candidates import (
    build_kama_candidates,
    candidate_metrics,
    regime_direction_summary,
)


def _prices(n=340):
    dates = pd.bdate_range("2020-01-01", periods=n)
    values = 100 * np.exp(np.arange(n) * 0.0002 + 0.02 * np.sin(np.arange(n) / 13))
    return pd.DataFrame({"Date": dates, "Close": values})


def _walkforward(prices):
    dates = pd.to_datetime(prices["Date"].iloc[260:-20])
    rows = []
    for date in dates:
        for horizon in (10, 20):
            rows.append({
                "ticker": "TEST.MI", "date": date, "horizon": horizon,
                "actual": 0.002 if horizon == 10 else 0.004,
                "category": "TEST", "isin": "TEST",
            })
    return pd.DataFrame(rows)


def test_kama_screen_produces_four_causal_candidates(tmp_path):
    prices = _prices()
    prices.to_csv(tmp_path / "TEST_MI.csv", index=False)
    wf = _walkforward(prices)
    base = build_kama_candidates(wf, tmp_path)
    assert set(base.model.unique()) == {
        "kama5_slope", "kama5_slope_shrink50",
        "kama_cloud_gap", "kama_cloud_gap_shrink50",
        "kama_cloud_regime",
    }
    assert base.prediction.notna().all()
    changed = prices.copy()
    changed.loc[changed.index[-1], "Close"] *= 1.5
    changed.to_csv(tmp_path / "TEST_MI.csv", index=False)
    altered = build_kama_candidates(wf, tmp_path)
    cols = ["ticker", "date", "horizon", "model", "prediction"]
    pd.testing.assert_frame_equal(
        base.loc[base.date < prices.Date.iloc[-2], cols].reset_index(drop=True),
        altered.loc[altered.date < prices.Date.iloc[-2], cols].reset_index(drop=True),
    )


def test_kama_screen_metrics_and_regime_summary_are_well_formed(tmp_path):
    prices = _prices()
    prices.to_csv(tmp_path / "TEST_MI.csv", index=False)
    candidates = build_kama_candidates(_walkforward(prices), tmp_path)
    metrics = candidate_metrics(candidates)
    assert set(metrics.model.unique()) == {
        "kama5_slope", "kama5_slope_shrink50",
        "kama_cloud_gap", "kama_cloud_gap_shrink50",
    }
    assert (metrics.n > 0).all()
    regime = regime_direction_summary(candidates)
    assert set(regime.period) == {"full", "last20pct"}
    assert set(regime.horizon) == {10, 20}
