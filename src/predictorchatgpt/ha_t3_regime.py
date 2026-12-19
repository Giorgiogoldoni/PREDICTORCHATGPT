from __future__ import annotations

import hashlib
import pandas as pd

from predictorchatgpt.candles import ha_t3_state, clean_positive_ohlc
from predictorchatgpt.kama_regime import append_regime_ledger, mature_regime_signals, regime_metrics

MODEL = "heikin_ashi_t3_regime"
MODEL_VERSION = hashlib.sha256(b"heikin_ashi_close_gt_tillson_t3_len5_vf0.7_slope5_v2_positive_bars").hexdigest()


def latest_ha_t3_signals(ohlc: pd.DataFrame, ticker: str, isin: str, category: str,
                         source_sha: str = "", run_id: str = "",
                         captured_at_utc: str | None = None) -> list[dict]:
    clean = clean_positive_ohlc(ohlc)
    if clean.empty:
        return []
    state = ha_t3_state(clean, length=5, volume_factor=0.7, slope_window=5)
    origin = pd.Timestamp(clean.index[-1]).date().isoformat()
    stamp = captured_at_utc or pd.Timestamp.now(tz="UTC").isoformat()
    return [{"ticker": ticker, "isin": isin, "category": category,
             "origin_date": origin, "horizon": h, "state": state,
             "model": MODEL, "model_version": MODEL_VERSION,
             "source_sha": source_sha, "run_id": run_id, "captured_at_utc": stamp}
            for h in (10, 20)]


def archive_and_evaluate(rows: list[dict], ledger_path, prices_dir, evaluations_path):
    appended = append_regime_ledger(ledger_path, rows)
    matured, evaluations = mature_regime_signals(ledger_path, prices_dir, evaluations_path)
    return appended, matured, evaluations, regime_metrics(evaluations)
