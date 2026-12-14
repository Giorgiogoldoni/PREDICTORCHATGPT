import numpy as np
import pandas as pd

from predictorchatgpt.engine import evaluate_forecasts, forecast_frame, kama


def prices(n=700):
    idx = pd.bdate_range("2020-01-01", periods=n)
    return pd.Series(100 * np.exp(np.arange(n) * 0.0002 + 0.01 * np.sin(np.arange(n) / 17)), index=idx)


def test_kama_is_causal_and_aligned():
    s = prices(100)
    base = kama(s)
    changed = s.copy()
    changed.iloc[-1] *= 5
    pd.testing.assert_series_equal(base.iloc[:-1], kama(changed).iloc[:-1])


def test_forecasts_only_include_10_and_20_sessions():
    result = forecast_frame(prices())
    assert len(result) > 0
    assert any(c.endswith("_10d") for c in result.columns)
    assert any(c.endswith("_20d") for c in result.columns)
    assert not any(c.endswith("_5d") or c.endswith("_60d") for c in result.columns)


def test_evaluation_excludes_unmatured_targets():
    s = prices(400)
    fc = forecast_frame(s)
    detail, metrics = evaluate_forecasts(s, fc, "TEST")
    assert not detail.empty
    assert detail.groupby("horizon").date.max().loc[20] < s.index[-1]
    assert set(metrics.horizon) == {10, 20}


def test_zero_forecast_has_no_directional_score():
    s = prices(400)
    fc = forecast_frame(s)
    detail, metrics = evaluate_forecasts(s, fc, "TEST")
    zero = metrics[metrics.model == "zero"]
    assert len(zero) == 2
    assert zero.directional_accuracy.isna().all()
    assert zero.balanced_accuracy.isna().all()
    assert (zero.directional_coverage == 0).all()


def test_metrics_compare_each_model_with_zero_baseline():
    s = prices(400)
    detail, metrics = evaluate_forecasts(s, forecast_frame(s), "TEST")
    assert {"mae_zero_baseline", "mae_skill_vs_zero", "balanced_accuracy", "directional_coverage"}.issubset(metrics.columns)
    assert (metrics.mae_zero_baseline >= 0).all()


def test_bad_prices_are_excluded_before_log_returns():
    s = prices(400)
    s.iloc[300] = -1
    fc = forecast_frame(s)
    assert (fc.close > 0).all()
