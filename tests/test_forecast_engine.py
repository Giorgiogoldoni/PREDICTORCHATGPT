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


from predictorchatgpt.engine import audit_price_series, classify_data_quality


def test_audit_distinguishes_daily_price_jump_from_history_gap():
    idx = pd.to_datetime(["2025-04-24", "2025-04-25", "2025-04-28"])
    s = pd.Series([49.32, 4928.50, 49.40], index=idx)
    flags = audit_price_series(s)
    assert len(flags) == 2
    assert all(x["flag"] == "absolute_daily_return_ge_50pct" for x in flags)
    assert all(x["gap_days"] <= 7 for x in flags)


def test_audit_does_not_call_multi_year_gap_a_daily_return():
    idx = pd.to_datetime(["2019-06-21", "2026-05-25"])
    s = pd.Series([50.45, 7.487], index=idx)
    flags = audit_price_series(s)
    assert len(flags) == 1
    assert flags[0]["flag"] == "calendar_gap_gt_7_days"
    assert np.isnan(flags[0]["daily_return"])
    assert flags[0]["gap_days"] > 7


def test_audit_accepts_normal_weekend_and_small_moves():
    idx = pd.to_datetime(["2026-06-05", "2026-06-08", "2026-06-09"])
    s = pd.Series([100.0, 100.5, 101.0], index=idx)
    assert audit_price_series(s) == []


from predictorchatgpt.engine import resolve_yahoo_symbol


def test_exchange_mapping_for_euronext_paris():
    assert resolve_yahoo_symbol("MCEU", "Euronext Paris") == "MCEU.PA"


def test_exchange_mapping_for_borsa_italiana_quality_etfs():
    for ticker in ("IWQU", "IEQU"):
        assert resolve_yahoo_symbol(ticker, "Borsa Italiana") == ticker + ".MI"


def test_quality_gate_warns_on_ordinary_gaps_without_excluding_series():
    flags = [{"flag": "calendar_gap_gt_7_days", "gap_days": 25}]
    assert classify_data_quality(flags, 1200) == ("downloaded_with_gaps", "warning_gaps", True)


def test_quality_gate_blocks_severe_gaps():
    flags = [{"flag": "calendar_gap_gt_7_days", "gap_days": 133}]
    assert classify_data_quality(flags, 1200) == ("data_quality_review", "blocked_severe_gap", False)


def test_quality_gate_blocks_large_price_jumps():
    flags = [{"flag": "absolute_daily_return_ge_50pct", "gap_days": 1}]
    assert classify_data_quality(flags, 1200) == ("data_quality_review", "blocked_price_anomaly", False)


def test_quality_gate_keeps_short_history_out_even_with_ordinary_gaps():
    flags = [{"flag": "calendar_gap_gt_7_days", "gap_days": 14}]
    assert classify_data_quality(flags, 147) == ("insufficient_history", "insufficient_history", False)


def test_ridge_forecasts_are_causal_to_the_forecast_origin():
    s = prices(900)
    base = forecast_frame(s)
    changed = s.copy()
    changed.iloc[-1] *= 3
    altered = forecast_frame(changed)
    cols = ["ridge_ml_10d", "ridge_ml_20d"]
    pd.testing.assert_frame_equal(
        base.loc[base.date < s.index[-1], ["date"] + cols].reset_index(drop=True),
        altered.loc[altered.date < s.index[-1], ["date"] + cols].reset_index(drop=True),
    )


def test_ridge_model_is_reported_for_both_horizons():
    result = forecast_frame(prices(900))
    assert "ridge_ml_10d" in result.columns
    assert "ridge_ml_20d" in result.columns
    assert result["ridge_ml_10d"].notna().any()
    assert result["ridge_ml_20d"].notna().any()



def test_ets_damped_forecasts_are_available_for_both_horizons():
    result = forecast_frame(prices(900))
    for horizon in (10, 20):
        column = f"ets_damped_{horizon}d"
        assert column in result.columns
        assert result[column].notna().any()
        assert np.isfinite(result[column].dropna()).all()


def test_ets_damped_forecasts_are_causal_to_the_forecast_origin():
    s = prices(900)
    base = forecast_frame(s)
    changed = s.copy()
    changed.iloc[-1] *= 3
    altered = forecast_frame(changed)
    columns = ["ets_damped_10d", "ets_damped_20d"]
    pd.testing.assert_frame_equal(
        base.loc[base.date < s.index[-1], ["date"] + columns].reset_index(drop=True),
        altered.loc[altered.date < s.index[-1], ["date"] + columns].reset_index(drop=True),
    )
