from __future__ import annotations

import os
from pathlib import Path
import pandas as pd

from predictorchatgpt.ha_t3_regime import latest_ha_t3_signals, archive_and_evaluate
from predictorchatgpt.kama_regime import EVAL_COLUMNS, regime_hac_inference
from predictorchatgpt.engine import resolve_yahoo_symbol

ROOT = Path(__file__).resolve().parents[1]
REGISTRY, DATA = ROOT / "data/universe_registry.csv", ROOT / "data/prices"
LEDGER, EVALUATIONS = ROOT / "archive/ha_t3_regime_ledger.csv", ROOT / "archive/ha_t3_regime_evaluations.csv"


def main():
    registry = pd.read_csv(REGISTRY).fillna("")
    coverage_path = ROOT / "reports/data_coverage.csv"
    eligible = None
    if coverage_path.exists():
        coverage = pd.read_csv(coverage_path).fillna("")
        eligible = set(coverage.loc[coverage["status"].isin(["downloaded", "downloaded_with_gaps"]), "yahoo_symbol"].astype(str))
    rows = []
    for _, item in registry.iterrows():
        ticker = resolve_yahoo_symbol(item.get("ticker", ""), item.get("listing_venue", ""))
        if not ticker or (eligible is not None and ticker not in eligible):
            continue
        path = DATA / (ticker.replace(".", "_") + ".csv")
        if not path.exists():
            continue
        frame = pd.read_csv(path, index_col=0, parse_dates=True)
        if not {"Open", "High", "Low", "Close"}.issubset(frame.columns):
            continue
        rows.extend(latest_ha_t3_signals(frame, ticker, str(item["isin"]), str(item["category"]),
                                         os.getenv("GITHUB_SHA", "local"),
                                         os.getenv("GITHUB_RUN_ID", "local")))
    appended, matured, evaluations, metrics = archive_and_evaluate(
        rows, LEDGER, DATA, EVALUATIONS
    )
    metrics.to_csv(ROOT / "reports/ha_t3_regime_prospective_metrics.csv", index=False)
    regime_hac_inference(evaluations).to_csv(
        ROOT / "reports/ha_t3_regime_hac_inference.csv", index=False
    )
    print(f"HA-T3 signals archived: {appended}; matured evaluations: {matured}; total: {len(evaluations)}")
    print(metrics.to_string(index=False))


if __name__ == "__main__":
    main()
