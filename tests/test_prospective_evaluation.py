from pathlib import Path

import numpy as np
import pandas as pd

from predictorchatgpt.evaluation import mature_forecasts, prospective_metrics, prospective_hac_inference


def _ledger(path: Path, origin="2026-01-02", horizon=10):
    path.parent.mkdir(parents=True, exist_ok=True)
    pd.DataFrame([{
        "ticker": "TEST.MI", "isin": "XX", "category": "global",
        "origin_date": origin, "close": 100.0, "horizon": horizon,
        "model": "zero", "prediction": 0.0, "model_version": "v1",
        "source_sha": "abc", "run_id": "1", "captured_at_utc": "2026-01-02T00:00:00Z",
    }]).to_csv(path, index=False)


def _prices(path: Path, count=11):
    path.mkdir(parents=True, exist_ok=True)
    dates = pd.bdate_range("2026-01-02", periods=count)
    pd.DataFrame({"Close": np.linspace(100, 110, count)}, index=dates).to_csv(path / "TEST_MI.csv")


def test_target_is_not_written_before_h_future_bars(tmp_path):
    ledger, prices = tmp_path / "ledger.csv", tmp_path / "prices"
    _ledger(ledger, horizon=10)
    _prices(prices, count=10)
    count, evaluations = mature_forecasts(ledger, prices, tmp_path / "eval.csv")
    assert count == 0
    assert evaluations.empty


def test_target_matures_after_exactly_h_future_bars_and_is_deduplicated(tmp_path):
    ledger, prices, output = tmp_path / "ledger.csv", tmp_path / "prices", tmp_path / "eval.csv"
    _ledger(ledger, horizon=10)
    _prices(prices, count=11)
    count, evaluations = mature_forecasts(ledger, prices, output)
    assert count == 1
    assert len(evaluations) == 1
    assert evaluations.iloc[0].target_date == "2026-01-16"
    assert evaluations.iloc[0].actual > 0
    count2, _ = mature_forecasts(ledger, prices, output)
    assert count2 == 0


def test_gap_and_extreme_jump_are_not_scored(tmp_path):
    ledger, prices = tmp_path / "ledger.csv", tmp_path / "prices"
    _ledger(ledger, horizon=10)
    _prices(prices, count=11)
    price_file = prices / "TEST_MI.csv"
    frame = pd.read_csv(price_file, index_col=0, parse_dates=True)
    frame.iloc[5, 0] *= 3
    frame.to_csv(price_file)
    count, evaluations = mature_forecasts(ledger, prices, tmp_path / "eval.csv")
    assert count == 0
    assert evaluations.empty


def test_metrics_compare_with_zero_and_report_coverage():
    frame = pd.DataFrame([{
        "horizon": 10, "model": "zero", "model_version": "v1",
        "category": "global", "ticker": "TEST.MI",
        "prediction": 0.0, "actual": 0.02,
    }])
    metrics = prospective_metrics(frame)
    assert metrics.iloc[0].mae == 0.02
    assert metrics.iloc[0].mae_skill_vs_zero == 0.0
    assert metrics.iloc[0].directional_coverage == 0.0



def test_hac_inference_aggregates_by_origin_date_and_reports_insufficient_sample():
    rows = []
    for day, actual in enumerate([0.02, -0.01, 0.03, -0.02, 0.01]):
        rows.append({
            "horizon": 10, "model": "candidate", "model_version": "v1",
            "origin_date": f"2026-02-{day + 1:02d}",
            "prediction": actual * 0.5, "actual": actual, "ticker": "A.MI",
        })
        rows.append({
            "horizon": 10, "model": "candidate", "model_version": "v1",
            "origin_date": f"2026-02-{day + 1:02d}",
            "prediction": actual * 0.5, "actual": actual, "ticker": "B.MI",
        })
    result = prospective_hac_inference(pd.DataFrame(rows))
    assert len(result) == 1
    assert result.iloc[0].n_origins == 5
    assert result.iloc[0].mean_improvement > 0
    assert result.iloc[0].inference_status == "normal_approx_hac_descriptive"

    short = prospective_hac_inference(pd.DataFrame(rows[:4]))
    assert short.iloc[0].n_origins == 2
    assert short.iloc[0].inference_status == "insufficient_origins_min_3"
