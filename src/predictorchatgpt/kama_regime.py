from __future__ import annotations

from pathlib import Path
import hashlib
import numpy as np
import pandas as pd

from predictorchatgpt.engine import kama

SIGNAL_COLUMNS = ["ticker", "isin", "category", "origin_date", "horizon", "state",
                  "model", "model_version", "source_sha", "run_id", "captured_at_utc"]
KEY = ["ticker", "origin_date", "horizon", "model", "model_version"]
EVAL_COLUMNS = ["ticker", "category", "origin_date", "target_date", "horizon", "state",
                "actual_direction", "model", "model_version", "source_sha", "run_id"]
EVAL_KEY = KEY


def latest_regime_signals(close: pd.Series, ticker: str, isin: str, category: str,
                          source_sha: str = "", run_id: str = "",
                          captured_at_utc: str | None = None) -> list[dict]:
    """Frozen KAMA5>KAMA10 plus rising KAMA5 rule, evaluated only at latest close."""
    s = pd.to_numeric(close, errors="coerce").dropna().astype(float)
    s = s[np.isfinite(s) & (s > 0)].sort_index()
    if len(s) < 20:
        return []
    fast, slow = kama(s, er_window=5), kama(s, er_window=10)
    spread = float(fast.iloc[-1] - slow.iloc[-1])
    slope = float(fast.iloc[-1] - fast.iloc[-6])
    state = 1 if spread > 0 and slope > 0 else (-1 if spread < 0 and slope < 0 else 0)
    origin = pd.Timestamp(s.index[-1]).date().isoformat()
    version = hashlib.sha256(b"kama5_gt_kama10_and_slope5_v1").hexdigest()
    stamp = captured_at_utc or pd.Timestamp.now(tz="UTC").isoformat()
    return [{"ticker": ticker, "isin": isin, "category": category,
             "origin_date": origin, "horizon": h, "state": state,
             "model": "kama_cloud_regime", "model_version": version,
             "source_sha": source_sha, "run_id": run_id, "captured_at_utc": stamp}
            for h in (10, 20)]


def append_regime_ledger(path: str | Path, rows: list[dict]) -> int:
    target = Path(path)
    target.parent.mkdir(parents=True, exist_ok=True)
    old = pd.read_csv(target) if target.exists() else pd.DataFrame(columns=SIGNAL_COLUMNS)
    if not rows:
        if not target.exists():
            old.to_csv(target, index=False)
        return 0
    incoming = pd.DataFrame(rows, columns=SIGNAL_COLUMNS)
    merged = pd.concat([old.reindex(columns=SIGNAL_COLUMNS), incoming], ignore_index=True)
    before = len(old)
    merged = merged.drop_duplicates(KEY, keep="first").sort_values(KEY).reset_index(drop=True)
    merged.to_csv(target, index=False)
    return len(merged) - before


def mature_regime_signals(ledger_path: str | Path, prices_dir: str | Path,
                          output_path: str | Path) -> tuple[int, pd.DataFrame]:
    ledger_file, root, output = Path(ledger_path), Path(prices_dir), Path(output_path)
    old = pd.read_csv(output) if output.exists() else pd.DataFrame(columns=EVAL_COLUMNS)
    if not ledger_file.exists():
        return 0, old
    ledger = pd.read_csv(ledger_file)
    known = set(map(tuple, old[EVAL_KEY].astype(str).itertuples(index=False, name=None))) if not old.empty else set()
    rows = []
    cache: dict[str, pd.Series | None] = {}
    for item in ledger.to_dict("records"):
        ticker = str(item["ticker"])
        horizon = int(item["horizon"])
        origin = pd.Timestamp(item["origin_date"])
        version = str(item["model_version"])
        key = (ticker, origin.date().isoformat(), str(horizon), str(item["model"]), version)
        if key in known:
            continue
        if ticker not in cache:
            path = root / (ticker.replace(".", "_") + ".csv")
            if path.exists():
                frame = pd.read_csv(path, index_col=0, parse_dates=True)
                close = pd.to_numeric(frame.get("Close"), errors="coerce").dropna().astype(float)
                close = close[np.isfinite(close) & (close > 0)].sort_index()
                close = close[~close.index.duplicated(keep="last")]
                cache[ticker] = close if not close.empty else None
            else:
                cache[ticker] = None
        close = cache[ticker]
        if close is None:
            continue
        dates = pd.DatetimeIndex(close.index).normalize()
        locs = np.flatnonzero(dates == origin.normalize())
        if len(locs) != 1:
            continue
        loc = int(locs[0])
        end = loc + horizon
        if end >= len(close):
            continue
        window = close.iloc[loc:end + 1]
        gaps = pd.Series(pd.to_datetime(window.index)).diff().dt.days.dropna()
        returns = window.pct_change(fill_method=None).dropna()
        if (gaps > 7).any() or (returns.abs() >= .50).any():
            continue
        actual = float(np.sign(np.log(float(window.iloc[-1]) / float(window.iloc[0]))))
        if actual == 0:
            continue
        rows.append({"ticker": ticker, "category": item.get("category"),
                     "origin_date": origin.date().isoformat(),
                     "target_date": pd.Timestamp(window.index[-1]).date().isoformat(),
                     "horizon": horizon, "state": int(item["state"]),
                     "actual_direction": int(actual), "model": item["model"],
                     "model_version": version, "source_sha": item.get("source_sha"),
                     "run_id": item.get("run_id")})
        known.add(key)
    incoming = pd.DataFrame(rows, columns=EVAL_COLUMNS)
    if not incoming.empty:
        merged = pd.concat([old.reindex(columns=EVAL_COLUMNS), incoming], ignore_index=True)
        merged = merged.drop_duplicates(EVAL_KEY, keep="first").sort_values(EVAL_KEY).reset_index(drop=True)
        merged.to_csv(output, index=False)
    else:
        merged = old.reindex(columns=EVAL_COLUMNS)
        if not output.exists():
            merged.to_csv(output, index=False)
    return len(incoming), merged


def regime_metrics(evaluations: pd.DataFrame) -> pd.DataFrame:
    columns = ["horizon", "n", "coverage", "directional_accuracy", "balanced_accuracy", "bull_precision", "bear_precision"]
    if evaluations.empty:
        return pd.DataFrame(columns=columns)
    rows = []
    for horizon, group in evaluations.groupby("horizon"):
        active = group[group["state"] != 0]
        actual, signal = active["actual_direction"], active["state"]
        pos, neg = actual > 0, actual < 0
        sensitivity = float((signal[pos] > 0).mean()) if pos.any() else np.nan
        specificity = float((signal[neg] < 0).mean()) if neg.any() else np.nan
        rows.append({"horizon": int(horizon), "n": len(group),
                     "coverage": float((group["state"] != 0).mean()),
                     "directional_accuracy": float((signal == actual).mean()) if len(active) else np.nan,
                     "balanced_accuracy": (sensitivity + specificity) / 2 if np.isfinite(sensitivity) and np.isfinite(specificity) else np.nan,
                     "bull_precision": float((actual[signal > 0] > 0).mean()) if (signal > 0).any() else np.nan,
                     "bear_precision": float((actual[signal < 0] < 0).mean()) if (signal < 0).any() else np.nan})
    return pd.DataFrame(rows, columns=columns)
