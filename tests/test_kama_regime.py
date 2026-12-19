import numpy as np
import pandas as pd

from predictorchatgpt.kama_regime import (
    append_regime_ledger, latest_regime_signals, mature_regime_signals, regime_metrics, regime_hac_inference
)


def test_latest_signal_is_two_horizons_and_neutral_or_directional():
    dates = pd.bdate_range("2020-01-01", periods=300)
    close = pd.Series(np.linspace(100, 160, len(dates)), index=dates)
    rows = latest_regime_signals(close, "TEST.MI", "XX", "equity")
    assert [r["horizon"] for r in rows] == [10, 20]
    assert rows[0]["state"] in (-1, 0, 1)
    assert rows[0]["state"] == rows[1]["state"]


def test_regime_ledger_is_append_only(tmp_path):
    path = tmp_path / "ledger.csv"
    row = {"ticker":"TEST.MI","isin":"XX","category":"eq","origin_date":"2026-01-02",
           "horizon":10,"state":1,"model":"kama_cloud_regime","model_version":"v1"}
    assert append_regime_ledger(path, [row]) == 1
    assert append_regime_ledger(path, [{**row, "state":-1}]) == 0
    assert pd.read_csv(path).iloc[0].state == 1


def test_regime_target_matures_only_after_h_bars(tmp_path):
    ledger, prices, output = tmp_path / "ledger.csv", tmp_path / "prices", tmp_path / "eval.csv"
    prices.mkdir()
    pd.DataFrame([{"ticker":"TEST.MI","isin":"XX","category":"eq","origin_date":"2026-01-02",
                   "horizon":10,"state":1,"model":"kama_cloud_regime","model_version":"v1"}]).to_csv(ledger,index=False)
    dates = pd.bdate_range("2026-01-02", periods=10)
    pd.DataFrame({"Close":np.linspace(100,110,10)},index=dates).to_csv(prices/"TEST_MI.csv")
    n, result = mature_regime_signals(ledger, prices, output)
    assert n == 0
    dates = pd.bdate_range("2026-01-02", periods=11)
    pd.DataFrame({"Close":np.linspace(100,110,11)},index=dates).to_csv(prices/"TEST_MI.csv")
    n, result = mature_regime_signals(ledger, prices, output)
    assert n == 1
    assert result.iloc[0].actual_direction == 1
    assert result.iloc[0].actual_log_return > 0
    assert regime_metrics(result).iloc[0].coverage == 1.0
    assert regime_metrics(result).iloc[0].mean_signed_log_return > 0
    assert regime_hac_inference(result).iloc[0].inference_status == "insufficient_origins_min_3"


def test_regime_hac_aggregates_cross_section_by_origin_date():
    from predictorchatgpt.kama_regime import regime_hac_inference
    rows = []
    for date, ret in [("2026-01-02", .01), ("2026-01-05", .02), ("2026-01-06", -.01)]:
        for ticker in ("A", "B"):
            rows.append({
                "ticker": ticker, "category": "eq", "origin_date": date,
                "horizon": 10, "state": 1, "actual_log_return": ret,
                "model": "test", "model_version": "v1",
            })
    result = regime_hac_inference(pd.DataFrame(rows))
    assert result.iloc[0].n_origins == 3
    assert result.iloc[0].n_active_observations == 6
    assert result.iloc[0].inference_status == "normal_approx_hac_descriptive"


def test_empty_legacy_evaluation_file_is_migrated_to_current_schema(tmp_path):
    ledger, prices, output = tmp_path / "ledger.csv", tmp_path / "prices", tmp_path / "eval.csv"
    prices.mkdir()
    pd.DataFrame([{
        "ticker": "TEST.MI", "isin": "XX", "category": "eq",
        "origin_date": "2026-01-02", "horizon": 10, "state": 1,
        "model": "kama_cloud_regime", "model_version": "v1",
    }]).to_csv(ledger, index=False)
    # Simulate an existing legacy header-only file from an earlier run.
    output.write_text("ticker,category,origin_date,target_date,horizon,state,actual_direction,model,model_version,source_sha,run_id\\n")
    n, result = mature_regime_signals(ledger, prices, output)
    assert n == 0
    assert "actual_log_return" in pd.read_csv(output).columns
    assert result.empty
