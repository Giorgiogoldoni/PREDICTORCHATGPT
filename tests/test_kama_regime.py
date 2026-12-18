import numpy as np
import pandas as pd

from predictorchatgpt.kama_regime import (
    append_regime_ledger, latest_regime_signals, mature_regime_signals, regime_metrics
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
    assert regime_metrics(result).iloc[0].coverage == 1.0
