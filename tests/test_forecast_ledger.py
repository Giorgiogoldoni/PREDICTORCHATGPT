from pathlib import Path

import pandas as pd

from predictorchatgpt.ledger import append_forecast_ledger


def test_forecast_ledger_appends_and_never_overwrites_first_forecast(tmp_path: Path):
    path = tmp_path / "archive" / "forecast_ledger.csv"
    first = [{
        "ticker": "TEST", "isin": "XX", "category": "global",
        "origin_date": "2026-12-17", "close": 100.0,
        "horizon": 10, "model": "historical_mean", "prediction": 0.01,
    }]
    assert append_forecast_ledger(path, first, source_sha="abc", model_version="v1", run_id="1") == 1
    revised = [{**first[0], "close": 101.0, "prediction": 0.20, "model_version": "v1"}]
    assert append_forecast_ledger(path, revised, source_sha="def", model_version="v1", run_id="2") == 0
    saved = pd.read_csv(path)
    assert len(saved) == 1
    assert saved.iloc[0].prediction == 0.01
    assert saved.iloc[0].source_sha == "abc"


def test_forecast_ledger_records_distinct_origins_and_skips_nan(tmp_path: Path):
    path = tmp_path / "forecast_ledger.csv"
    rows = [
        {"ticker": "TEST", "origin_date": "2026-12-17", "horizon": 10, "model": "zero", "prediction": 0.0},
        {"ticker": "TEST", "origin_date": "2026-12-18", "horizon": 10, "model": "zero", "prediction": 0.0},
        {"ticker": "TEST", "origin_date": "2026-12-18", "horizon": 20, "model": "ridge_ml", "prediction": float("nan")},
    ]
    assert append_forecast_ledger(path, rows, model_version="v1", source_sha="abc") == 2
    saved = pd.read_csv(path)
    assert len(saved) == 2
    assert set(saved.origin_date) == {"2026-12-17", "2026-12-18"}



def test_new_engine_fingerprint_is_a_distinct_forecast_version(tmp_path: Path):
    path = tmp_path / "forecast_ledger.csv"
    first = [{
        "ticker": "TEST", "origin_date": "2026-12-17", "horizon": 10,
        "model": "historical_mean", "prediction": 0.01,
    }]
    assert append_forecast_ledger(path, first, model_version="v1") == 1
    assert append_forecast_ledger(path, first, model_version="v2") == 1
    saved = pd.read_csv(path)
    assert len(saved) == 2
    assert set(saved.model_version) == {"v1", "v2"}
