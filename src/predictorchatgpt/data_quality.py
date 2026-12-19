from __future__ import annotations

from pathlib import Path
import pandas as pd

ELIGIBLE_STATUSES = {"downloaded", "downloaded_with_gaps"}


def eligible_price_paths(prices_dir: Path, coverage_path: Path) -> list[Path]:
    """Fail closed: only screen ETF histories accepted by the main data audit."""
    if not coverage_path.exists():
        raise FileNotFoundError(f"Required data-quality report not found: {coverage_path}")
    coverage = pd.read_csv(coverage_path).fillna("")
    required = {"yahoo_symbol", "status"}
    if not required.issubset(coverage.columns):
        raise ValueError(f"Coverage report must contain columns: {sorted(required)}")
    eligible = set(
        coverage.loc[coverage["status"].isin(ELIGIBLE_STATUSES), "yahoo_symbol"].astype(str)
    )
    return [
        path for path in sorted(prices_dir.glob("*.csv"))
        if path.stem.replace("_", ".") in eligible
    ]
