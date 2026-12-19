from pathlib import Path
import pandas as pd

from scripts.screen_kama_cloud_exhaustion import eligible_price_paths


def test_cloud_exhaustion_uses_only_quality_eligible_histories(tmp_path: Path):
    prices = tmp_path / "prices"
    prices.mkdir()
    for name in ("GOOD_Mi.csv", "GAP_Mi.csv", "BAD_Mi.csv"):
        (prices / name).write_text("Date,Close\n2026-01-01,100\n")

    coverage = tmp_path / "data_coverage.csv"
    pd.DataFrame([
        {"yahoo_symbol": "GOOD.Mi", "status": "downloaded"},
        {"yahoo_symbol": "GAP.Mi", "status": "downloaded_with_gaps"},
        {"yahoo_symbol": "BAD.Mi", "status": "data_quality_review"},
    ]).to_csv(coverage, index=False)

    selected = eligible_price_paths(prices, coverage)
    assert {p.name for p in selected} == {"GOOD_Mi.csv", "GAP_Mi.csv"}


def test_cloud_exhaustion_fails_closed_without_quality_report(tmp_path: Path):
    prices = tmp_path / "prices"
    prices.mkdir()
    (prices / "ANY_Mi.csv").write_text("Date,Close\n2026-01-01,100\n")

    try:
        eligible_price_paths(prices, tmp_path / "missing.csv")
    except FileNotFoundError:
        pass
    else:
        raise AssertionError("Missing quality report must block the screen")
