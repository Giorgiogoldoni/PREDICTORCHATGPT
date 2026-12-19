from __future__ import annotations

import hashlib
import os
from pathlib import Path
import pandas as pd

from predictorchatgpt.kama_regime import latest_regime_signals, append_regime_ledger, mature_regime_signals, regime_metrics, regime_hac_inference
from predictorchatgpt.engine import resolve_yahoo_symbol

ROOT = Path(__file__).resolve().parents[1]
REGISTRY, DATA = ROOT / "data/universe_registry.csv", ROOT / "data/prices"
LEDGER, EVALUATIONS = ROOT / "archive/kama_regime_ledger.csv", ROOT / "archive/kama_regime_evaluations.csv"


def main():
    registry = pd.read_csv(REGISTRY).fillna("")
    source_sha, run_id = os.getenv("GITHUB_SHA", "local"), os.getenv("GITHUB_RUN_ID", "local")
    version = hashlib.sha256(b"kama5_gt_kama10_and_slope5_v1").hexdigest()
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
        if "Close" not in frame:
            continue
        rows.extend(latest_regime_signals(frame["Close"], ticker, str(item["isin"]),
                                          str(item["category"]), source_sha, run_id))
    appended = append_regime_ledger(LEDGER, rows)
    matured, evaluations = mature_regime_signals(LEDGER, DATA, EVALUATIONS)
    metrics = regime_metrics(evaluations)
    metrics.to_csv(ROOT / "reports/kama_regime_prospective_metrics.csv", index=False)
    regime_hac_inference(evaluations).to_csv(
        ROOT / "reports/kama_regime_hac_inference.csv", index=False
    )
    print(f"KAMA regime signals archived: {appended}; matured evaluations: {matured}; total: {len(evaluations)}")
    print(metrics.to_string(index=False))


if __name__ == "__main__":
    main()
