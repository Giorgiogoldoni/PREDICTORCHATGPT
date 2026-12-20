from __future__ import annotations

import hashlib
import pandas as pd

from predictorchatgpt.kama_regime import (
    append_regime_ledger,
    latest_regime_signals,
    mature_regime_signals,
    regime_metrics,
)
from predictorchatgpt.ha_t3_regime import latest_ha_t3_signals
from predictorchatgpt.candles import clean_positive_ohlc

MODEL = "kama_ha_contrarian_agreement"
HORIZONS = (5, 10, 20)  # 5 sessions is the primary decision horizon.
MODEL_VERSION = hashlib.sha256(
    b"kama5_gt_kama10_slope5_and_ha_close_gt_t3_len5_vf0.7_slope5_inverse_v2_horizons_5_10_20"
).hexdigest()


def contrarian_agreement_state(kama_state: int, ha_t3_state: int) -> int:
    """Reverse only a non-neutral agreement; disagreement and neutral stay flat."""
    if int(kama_state) != 0 and int(kama_state) == int(ha_t3_state):
        return -int(kama_state)
    return 0


def latest_contrarian_signals(
    ohlc: pd.DataFrame,
    ticker: str,
    isin: str,
    category: str,
    source_sha: str = "",
    run_id: str = "",
    captured_at_utc: str | None = None,
) -> list[dict]:
    clean = clean_positive_ohlc(ohlc)
    if clean.empty:
        return []
    kama_rows = latest_regime_signals(
        clean["Close"], ticker, isin, category, source_sha, run_id, captured_at_utc
    )
    ha_rows = latest_ha_t3_signals(
        clean, ticker, isin, category, source_sha, run_id, captured_at_utc
    )
    if not kama_rows or not ha_rows:
        return []
    if kama_rows[0]["origin_date"] != ha_rows[0]["origin_date"]:
        return []
    state = contrarian_agreement_state(kama_rows[0]["state"], ha_rows[0]["state"])
    origin = kama_rows[0]["origin_date"]
    stamp = captured_at_utc or pd.Timestamp.now(tz="UTC").isoformat()
    return [
        {
            "ticker": ticker,
            "isin": isin,
            "category": category,
            "origin_date": origin,
            "horizon": horizon,
            "state": state,
            "model": MODEL,
            "model_version": MODEL_VERSION,
            "source_sha": source_sha,
            "run_id": run_id,
            "captured_at_utc": stamp,
        }
        for horizon in HORIZONS
    ]


def archive_and_evaluate(rows, ledger_path, prices_dir, evaluations_path):
    appended = append_regime_ledger(ledger_path, rows)
    matured, evaluations = mature_regime_signals(
        ledger_path, prices_dir, evaluations_path
    )
    return appended, matured, evaluations, regime_metrics(evaluations)
