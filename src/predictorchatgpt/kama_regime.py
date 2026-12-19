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
                "actual_direction", "actual_log_return", "model", "model_version", "source_sha", "run_id"]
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
                     "actual_direction": int(actual), "actual_log_return": float(np.log(float(window.iloc[-1]) / float(window.iloc[0]))), "model": item["model"],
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
    # Always persist the current schema, including when no targets have matured.
    # This migrates legacy header-only evaluation files without fabricating observations.
    merged.to_csv(output, index=False)
    return len(incoming), merged


def regime_metrics(evaluations: pd.DataFrame) -> pd.DataFrame:
    """Descriptive performance by horizon/model/version and, where possible, ETF/category."""
    columns = [
        "horizon", "model", "model_version", "category", "ticker", "n",
        "active_n", "coverage", "directional_accuracy", "balanced_accuracy",
        "bull_precision", "bear_precision", "mean_signed_log_return",
        "median_signed_log_return", "positive_signal_return_rate",
    ]
    if evaluations.empty:
        return pd.DataFrame(columns=columns)
    frame = evaluations.copy()
    frame["actual_direction"] = pd.to_numeric(frame["actual_direction"], errors="coerce")
    frame["state"] = pd.to_numeric(frame["state"], errors="coerce")
    frame["actual_log_return"] = pd.to_numeric(frame.get("actual_log_return"), errors="coerce")
    group_cols = ["horizon", "model", "model_version"]
    for optional in ("category", "ticker"):
        if optional in frame.columns:
            group_cols.append(optional)
    rows = []
    for keys, group in frame.groupby(group_cols, dropna=False):
        active = group[group["state"] != 0].dropna(subset=["actual_direction"])
        actual, signal = active["actual_direction"], active["state"]
        pos, neg = actual > 0, actual < 0
        sensitivity = float((signal[pos] > 0).mean()) if pos.any() else np.nan
        specificity = float((signal[neg] < 0).mean()) if neg.any() else np.nan
        signed = active["state"] * active["actual_log_return"]
        rows.append(dict(zip(group_cols, keys)) | {
            "n": len(group), "active_n": len(active),
            "coverage": float(len(active) / len(group)) if len(group) else np.nan,
            "directional_accuracy": float((signal == actual).mean()) if len(active) else np.nan,
            "balanced_accuracy": (sensitivity + specificity) / 2 if np.isfinite(sensitivity) and np.isfinite(specificity) else np.nan,
            "bull_precision": float((actual[signal > 0] > 0).mean()) if (signal > 0).any() else np.nan,
            "bear_precision": float((actual[signal < 0] < 0).mean()) if (signal < 0).any() else np.nan,
            "mean_signed_log_return": float(signed.mean()) if signed.notna().any() else np.nan,
            "median_signed_log_return": float(signed.median()) if signed.notna().any() else np.nan,
            "positive_signal_return_rate": float((signed > 0).mean()) if signed.notna().any() else np.nan,
        })
    return pd.DataFrame(rows, columns=columns).sort_values(["horizon", "model", "category", "ticker"], na_position="first")


def regime_hac_inference(evaluations: pd.DataFrame, max_lag: int | None = None) -> pd.DataFrame:
    """Newey-West inference on date-level cross-sectional mean signed returns.

    Each active ETF contributes state * realized log return. ETF observations are
    averaged within origin date before HAC, avoiding pseudo-replication within a date.
    Neutral signals are excluded from return-per-signal but retained in coverage metrics.
    """
    import math
    columns = [
        "horizon", "model", "model_version", "n_origins", "n_active_observations",
        "mean_signed_log_return", "hac_se", "ci95_low", "ci95_high",
        "z_stat", "p_value_two_sided", "hac_lag", "inference_status",
    ]
    if evaluations.empty:
        return pd.DataFrame(columns=columns)
    frame = evaluations.copy()
    frame["state"] = pd.to_numeric(frame["state"], errors="coerce")
    frame["actual_log_return"] = pd.to_numeric(frame.get("actual_log_return"), errors="coerce")
    frame = frame.replace([np.inf, -np.inf], np.nan).dropna(subset=["state", "actual_log_return", "origin_date"])
    frame = frame[frame["state"] != 0].copy()
    frame["signed_return"] = frame["state"] * frame["actual_log_return"]
    rows = []
    for (horizon, model, version), group in frame.groupby(["horizon", "model", "model_version"], dropna=False):
        daily = group.groupby("origin_date")["signed_return"].mean().sort_index()
        values = daily.to_numpy(dtype=float)
        n = len(values)
        lag = min(int(max_lag if max_lag is not None else max(int(horizon) - 1, 0)), max(n - 1, 0))
        mean = float(values.mean()) if n else np.nan
        if n < 3:
            rows.append({
                "horizon": horizon, "model": model, "model_version": version,
                "n_origins": n, "n_active_observations": len(group),
                "mean_signed_log_return": mean, "hac_se": np.nan,
                "ci95_low": np.nan, "ci95_high": np.nan, "z_stat": np.nan,
                "p_value_two_sided": np.nan, "hac_lag": lag,
                "inference_status": "insufficient_origins_min_3",
            })
            continue
        centered = values - mean
        gamma0 = float(np.dot(centered, centered) / n)
        long_run_var = gamma0
        for k in range(1, lag + 1):
            gamma = float(np.dot(centered[k:], centered[:-k]) / n)
            long_run_var += 2.0 * (1.0 - k / (lag + 1.0)) * gamma
        se = float(np.sqrt(max(long_run_var, 0.0) / n))
        z = mean / se if se > 0 else np.nan
        p = float(math.erfc(abs(z) / np.sqrt(2.0))) if np.isfinite(z) else np.nan
        rows.append({
            "horizon": horizon, "model": model, "model_version": version,
            "n_origins": n, "n_active_observations": len(group),
            "mean_signed_log_return": mean, "hac_se": se,
            "ci95_low": mean - 1.96 * se, "ci95_high": mean + 1.96 * se,
            "z_stat": z, "p_value_two_sided": p, "hac_lag": lag,
            "inference_status": "normal_approx_hac_descriptive",
        })
    return pd.DataFrame(rows, columns=columns).sort_values(["horizon", "model"])
