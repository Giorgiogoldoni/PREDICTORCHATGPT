from __future__ import annotations

from pathlib import Path
import math
import numpy as np
import pandas as pd

EVALUATION_COLUMNS = [
    "ticker", "isin", "category", "origin_date", "target_date", "horizon",
    "model", "prediction", "actual", "model_version", "source_sha", "run_id",
    "price_origin_close", "price_target_close", "ledger_close", "adjustment_ratio",
    "evaluated_at_utc",
]
EVALUATION_KEY = ["ticker", "origin_date", "horizon", "model", "model_version"]


def _load_close(path: Path) -> pd.Series | None:
    if not path.exists():
        return None
    frame = pd.read_csv(path, index_col=0, parse_dates=True)
    if "Close" not in frame.columns:
        return None
    close = pd.to_numeric(frame["Close"], errors="coerce").dropna().astype(float)
    close = close[np.isfinite(close) & (close > 0)].sort_index()
    close = close[~close.index.duplicated(keep="last")]
    return close if not close.empty else None


def mature_forecasts(
    ledger_path: str | Path,
    prices_dir: str | Path,
    evaluations_path: str | Path,
    *,
    source_sha: str = "",
    run_id: str = "",
    evaluated_at_utc: str | None = None,
) -> tuple[int, pd.DataFrame]:
    """Append matured, quality-screened outcomes; never rewrite forecast history."""
    ledger_file, prices_root, output = Path(ledger_path), Path(prices_dir), Path(evaluations_path)
    output.parent.mkdir(parents=True, exist_ok=True)
    if not ledger_file.exists():
        empty = pd.DataFrame(columns=EVALUATION_COLUMNS)
        empty.to_csv(output, index=False)
        return 0, empty
    ledger = pd.read_csv(ledger_file).replace({np.nan: None})
    existing = pd.read_csv(output) if output.exists() else pd.DataFrame(columns=EVALUATION_COLUMNS)
    known = set()
    if not existing.empty:
        known = set(map(tuple, existing[EVALUATION_KEY].astype(str).itertuples(index=False, name=None)))
    cache: dict[str, pd.Series | None] = {}
    rows = []
    stamp = evaluated_at_utc or pd.Timestamp.now(tz="UTC").isoformat()

    for item in ledger.to_dict("records"):
        ticker = str(item.get("ticker") or "")
        try:
            horizon = int(item.get("horizon"))
            prediction = float(item.get("prediction"))
            origin = pd.Timestamp(item.get("origin_date"))
            model_version = str(item.get("model_version") or "")
        except (TypeError, ValueError):
            continue
        if not ticker or horizon not in (5, 10, 20) or not np.isfinite(prediction):
            continue
        key = (ticker, origin.date().isoformat(), str(horizon), str(item.get("model") or ""), model_version)
        if key in known:
            continue
        filename = ticker.replace(".", "_") + ".csv"
        if ticker not in cache:
            cache[ticker] = _load_close(prices_root / filename)
        close = cache[ticker]
        if close is None:
            continue
        dates = pd.DatetimeIndex(pd.to_datetime(close.index)).normalize()
        matches = np.flatnonzero(dates == origin.normalize())
        if len(matches) != 1:
            continue
        loc = int(matches[0])
        target_loc = loc + horizon
        if target_loc >= len(close):
            continue
        path = close.iloc[loc:target_loc + 1]
        if len(path) != horizon + 1:
            continue
        calendar_gaps = pd.Series(pd.to_datetime(path.index)).diff().dt.days.dropna()
        if (calendar_gaps > 7).any():
            continue
        daily_returns = path.pct_change(fill_method=None).dropna()
        if (daily_returns.abs() >= 0.50).any():
            continue
        origin_price, target_price = float(path.iloc[0]), float(path.iloc[-1])
        if origin_price <= 0 or target_price <= 0:
            continue
        ledger_close = pd.to_numeric(pd.Series([item.get("close")]), errors="coerce").iloc[0]
        rows.append({
            "ticker": ticker, "isin": item.get("isin"), "category": item.get("category"),
            "origin_date": origin.date().isoformat(),
            "target_date": pd.Timestamp(path.index[-1]).date().isoformat(),
            "horizon": horizon, "model": item.get("model"),
            "prediction": prediction, "actual": float(np.log(target_price / origin_price)),
            "model_version": model_version, "source_sha": source_sha or item.get("source_sha"),
            "run_id": run_id, "price_origin_close": origin_price,
            "price_target_close": target_price,
            "ledger_close": ledger_close if pd.notna(ledger_close) else np.nan,
            "adjustment_ratio": origin_price / float(ledger_close) if pd.notna(ledger_close) and float(ledger_close) > 0 else np.nan,
            "evaluated_at_utc": stamp,
        })
        known.add(key)

    incoming = pd.DataFrame(rows, columns=EVALUATION_COLUMNS)
    if not incoming.empty:
        combined = pd.concat([existing.reindex(columns=EVALUATION_COLUMNS), incoming], ignore_index=True)
        combined = combined.drop_duplicates(subset=EVALUATION_KEY, keep="first")
        combined = combined.sort_values(EVALUATION_KEY).reset_index(drop=True)
        combined.to_csv(output, index=False)
    else:
        if not output.exists():
            existing.reindex(columns=EVALUATION_COLUMNS).to_csv(output, index=False)
        combined = existing.reindex(columns=EVALUATION_COLUMNS)
    return len(incoming), combined


def prospective_metrics(evaluations: pd.DataFrame) -> pd.DataFrame:
    columns = [
        "horizon", "model", "model_version", "category", "ticker", "n",
        "mae", "rmse", "mae_zero", "mae_skill_vs_zero",
        "directional_accuracy", "balanced_accuracy", "directional_coverage", "correlation",
    ]
    if evaluations.empty:
        return pd.DataFrame(columns=columns)
    frame = evaluations.copy()
    frame["error"] = frame["prediction"].astype(float) - frame["actual"].astype(float)
    frame["abs_error"] = frame["error"].abs()
    frame["sq_error"] = frame["error"] ** 2
    frame["covered"] = frame["prediction"].astype(float) != 0
    frame["hit"] = np.where(frame["covered"], np.sign(frame["prediction"].astype(float)) == np.sign(frame["actual"].astype(float)), np.nan)
    records = []
    group_cols = ["horizon", "model", "model_version", "category", "ticker"]
    for keys, group in frame.groupby(group_cols, dropna=False):
        actual = group["actual"].astype(float)
        pred = group["prediction"].astype(float)
        pos, neg = actual > 0, actual < 0
        covered = group["covered"]
        sensitivity = float((np.sign(pred[pos]) == 1).mean()) if pos.any() else np.nan
        specificity = float((np.sign(pred[neg]) == -1).mean()) if neg.any() else np.nan
        balanced = (sensitivity + specificity) / 2 if np.isfinite(sensitivity) and np.isfinite(specificity) else np.nan
        mae = float(group["abs_error"].mean())
        zero_mae = float(actual.abs().mean())
        records.append(dict(zip(group_cols, keys)) | {
            "n": len(group), "mae": mae, "rmse": float(np.sqrt(group["sq_error"].mean())),
            "mae_zero": zero_mae,
            "mae_skill_vs_zero": 1 - mae / zero_mae if zero_mae > 0 else np.nan,
            "directional_accuracy": float(group.loc[covered, "hit"].mean()) if covered.any() else np.nan,
            "balanced_accuracy": balanced, "directional_coverage": float(covered.mean()),
            "correlation": float(pred.corr(actual)) if len(group) > 1 else np.nan,
        })
    return pd.DataFrame(records, columns=columns).sort_values(["horizon", "model", "category", "ticker"])


def prospective_hac_inference(evaluations: pd.DataFrame, max_lag: int | None = None) -> pd.DataFrame:
    """Paired MAE improvement vs zero, aggregated by origin date with Newey-West HAC.

    Positive improvement means the model's absolute error is smaller than zero's.
    Cross-sectional ETF observations are averaged within each origin date before
    inference, avoiding treating same-date ETFs as independent observations.
    """
    columns = [
        "horizon", "model", "model_version", "n_origins", "mean_improvement",
        "hac_se", "ci95_low", "ci95_high", "z_stat", "p_value_two_sided",
        "hac_lag", "inference_status",
    ]
    if evaluations.empty:
        return pd.DataFrame(columns=columns)
    frame = evaluations.copy()
    frame["prediction"] = pd.to_numeric(frame["prediction"], errors="coerce")
    frame["actual"] = pd.to_numeric(frame["actual"], errors="coerce")
    frame = frame.replace([np.inf, -np.inf], np.nan).dropna(subset=["prediction", "actual", "origin_date"])
    frame["improvement"] = frame["actual"].abs() - (frame["prediction"] - frame["actual"]).abs()
    rows = []
    for (horizon, model, version), group in frame.groupby(["horizon", "model", "model_version"], dropna=False):
        daily = group.groupby("origin_date")["improvement"].mean().sort_index()
        values = daily.to_numpy(dtype=float)
        n = len(values)
        lag = min(int(max_lag if max_lag is not None else max(int(horizon) - 1, 0)), n - 1)
        mean = float(values.mean()) if n else np.nan
        if n < 3:
            rows.append({"horizon": horizon, "model": model, "model_version": version,
                         "n_origins": n, "mean_improvement": mean, "hac_se": np.nan,
                         "ci95_low": np.nan, "ci95_high": np.nan, "z_stat": np.nan,
                         "p_value_two_sided": np.nan, "hac_lag": lag,
                         "inference_status": "insufficient_origins_min_3"})
            continue
        centered = values - mean
        gamma0 = float(np.dot(centered, centered) / n)
        long_run_var = gamma0
        for k in range(1, lag + 1):
            gamma = float(np.dot(centered[k:], centered[:-k]) / n)
            weight = 1.0 - k / (lag + 1.0)
            long_run_var += 2.0 * weight * gamma
        variance_mean = max(long_run_var, 0.0) / n
        se = float(np.sqrt(variance_mean))
        z = mean / se if se > 0 else np.nan
        p = float(math.erfc(abs(z) / np.sqrt(2.0))) if np.isfinite(z) else np.nan
        rows.append({"horizon": horizon, "model": model, "model_version": version,
                     "n_origins": n, "mean_improvement": mean, "hac_se": se,
                     "ci95_low": mean - 1.96 * se, "ci95_high": mean + 1.96 * se,
                     "z_stat": z, "p_value_two_sided": p, "hac_lag": lag,
                     "inference_status": "normal_approx_hac_descriptive"})
    return pd.DataFrame(rows, columns=columns).sort_values(["horizon", "model"])
