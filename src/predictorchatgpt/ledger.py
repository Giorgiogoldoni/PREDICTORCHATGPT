from __future__ import annotations

from pathlib import Path
import numpy as np
import pandas as pd

LEDGER_COLUMNS = [
    "ticker", "isin", "category", "origin_date", "close", "horizon",
    "model", "prediction", "model_version", "source_sha", "run_id", "captured_at_utc",
]
LEDGER_KEY = ["ticker", "origin_date", "horizon", "model", "model_version"]


def append_forecast_ledger(
    path: str | Path,
    snapshots: list[dict],
    *,
    source_sha: str = "",
    model_version: str = "",
    run_id: str = "",
    captured_at_utc: str | None = None,
) -> int:
    """Append first-seen forecasts only; never revise an archived forecast."""
    target = Path(path)
    target.parent.mkdir(parents=True, exist_ok=True)
    existing = pd.read_csv(target) if target.exists() else pd.DataFrame(columns=LEDGER_COLUMNS)
    if not snapshots:
        if not target.exists():
            existing.to_csv(target, index=False)
        return 0

    rows = []
    for item in snapshots:
        prediction = item.get("prediction")
        if prediction is None or pd.isna(prediction) or not np.isfinite(float(prediction)):
            continue
        row = {key: item.get(key) for key in ("ticker", "isin", "category", "origin_date", "close", "horizon", "model", "prediction")}
        row.update(model_version=model_version, source_sha=source_sha, run_id=run_id, captured_at_utc=captured_at_utc or pd.Timestamp.now(tz="UTC").isoformat())
        rows.append(row)
    if not rows:
        if not target.exists():
            existing.to_csv(target, index=False)
        return 0

    incoming = pd.DataFrame(rows, columns=LEDGER_COLUMNS)
    before = len(existing)
    combined = pd.concat([existing.reindex(columns=LEDGER_COLUMNS), incoming], ignore_index=True)
    combined = combined.drop_duplicates(subset=LEDGER_KEY, keep="first")
    combined = combined.sort_values(LEDGER_KEY).reset_index(drop=True)
    combined.to_csv(target, index=False)
    return len(combined) - before
