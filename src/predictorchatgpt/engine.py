from __future__ import annotations

import numpy as np
import pandas as pd

HORIZONS = (5, 10, 20)


def kama(close: pd.Series, er_window: int = 10, fast: int = 2, slow: int = 30) -> pd.Series:
    close = close.astype(float)
    change = close.diff(er_window).abs()
    volatility = close.diff().abs().rolling(er_window).sum()
    efficiency = (change / volatility.replace(0, np.nan)).fillna(0.0)
    fast_sc, slow_sc = 2 / (fast + 1), 2 / (slow + 1)
    smoothing = (efficiency * (fast_sc - slow_sc) + slow_sc) ** 2
    out = pd.Series(np.nan, index=close.index, dtype=float)
    valid = close.dropna()
    if valid.empty:
        return out
    first = valid.index[0]
    out.loc[first] = close.loc[first]
    for i in range(close.index.get_loc(first) + 1, len(close)):
        idx, prev = close.index[i], close.index[i - 1]
        if pd.isna(close.loc[idx]):
            continue
        if pd.isna(out.loc[prev]):
            out.loc[idx] = close.loc[idx]
        else:
            out.loc[idx] = out.loc[prev] + smoothing.loc[idx] * (close.loc[idx] - out.loc[prev])
    return out


def _ridge_walk_forward(close: pd.Series, horizons=HORIZONS, min_train: int = 252, window: int = 756, alpha: float = 10.0) -> dict[int, np.ndarray]:
    """Causal ridge forecasts: a training label must have matured by the forecast date."""
    s = close.astype(float)
    logp = np.log(s)
    r = logp.diff()
    km = kama(s)
    x = pd.DataFrame({
        "ret_5": logp - logp.shift(5),
        "ret_10": logp - logp.shift(10),
        "ret_20": logp - logp.shift(20),
        "ret_60": logp - logp.shift(60),
        "vol_20": r.rolling(20).std(),
        "vol_60": r.rolling(60).std(),
        "kama_slope_10": np.log(km / km.shift(10)),
        "kama_slope_30": np.log(km / km.shift(30)),
        "drawdown_20": logp - logp.rolling(20).max(),
        "drawdown_60": logp - logp.rolling(60).max(),
    }, index=s.index).replace([np.inf, -np.inf], np.nan)
    xa = x.to_numpy(dtype=float)
    results = {}
    for h in horizons:
        y = (logp.shift(-h) - logp).to_numpy(dtype=float)
        pred = np.full(len(s), np.nan, dtype=float)
        for i in range(len(s)):
            # At origin i, only labels ending on or before i are observable: j + h <= i.
            end = i - h + 1
            if end <= 0:
                continue
            ids = np.arange(max(0, end - window), end)
            valid = np.isfinite(y[ids]) & np.isfinite(xa[ids]).all(axis=1)
            ids = ids[valid]
            if len(ids) < min_train or not np.isfinite(xa[i]).all():
                continue
            xt, yt = xa[ids], y[ids]
            mu, sd = xt.mean(axis=0), xt.std(axis=0)
            sd[sd < 1e-10] = 1.0
            z, z0 = (xt - mu) / sd, (xa[i] - mu) / sd
            design = np.column_stack([np.ones(len(z)), z])
            penalty = np.eye(design.shape[1]) * alpha
            penalty[0, 0] = 0.0
            try:
                beta = np.linalg.solve(design.T @ design + penalty, design.T @ yt)
                pred[i] = float(np.r_[1.0, z0] @ beta)
            except np.linalg.LinAlgError:
                continue
        results[h] = pred
    return results


def _ets_damped_walk_forward(log_returns: pd.Series, horizons=HORIZONS,
                            alpha: float = 0.20, beta: float = 0.05,
                            damping: float = 0.98) -> dict[int, np.ndarray]:
    """Causal damped-trend ETS candidate; fixed parameters, no future observations."""
    values = pd.to_numeric(log_returns, errors="coerce").to_numpy(dtype=float)
    results = {int(h): np.full(len(values), np.nan, dtype=float) for h in horizons}
    level, trend = np.nan, 0.0
    for i, observation in enumerate(values):
        if not np.isfinite(observation):
            continue
        if not np.isfinite(level):
            level, trend = float(observation), 0.0
        else:
            previous_level = level
            level = alpha * float(observation) + (1.0 - alpha) * (level + damping * trend)
            trend = beta * (level - previous_level) + (1.0 - beta) * damping * trend
        for h in results:
            steps = np.arange(1, h + 1, dtype=float)
            results[h][i] = float(h * level + trend * np.sum(damping ** steps))
    return results


def forecast_frame(close: pd.Series, min_history: int = 252) -> pd.DataFrame:
    s = close.dropna().astype(float).sort_index()
    s = s[np.isfinite(s) & (s > 0)]
    if s.index.has_duplicates:
        s = s[~s.index.duplicated(keep="last")]
    logret = np.log(s / s.shift(1))
    km, vol20 = kama(s), logret.rolling(20).std()
    ridge = _ridge_walk_forward(s)
    ets = _ets_damped_walk_forward(logret)
    out = []
    for i in range(min_history, len(s)):
        date, price = s.index[i], s.iloc[i]
        # At date i, all features use data available no later than i.
        hist_r = logret.iloc[1:i + 1].dropna()
        if len(hist_r) < min_history - 1:
            continue
        row = {"date": date, "close": price}
        for h in HORIZONS:
            row[f"zero_{h}d"] = 0.0
            row[f"ridge_ml_{h}d"] = float(ridge[h][i]) if np.isfinite(ridge[h][i]) else np.nan
            row[f"ets_damped_{h}d"] = float(ets[h][i]) if np.isfinite(ets[h][i]) else np.nan
            row[f"historical_mean_{h}d"] = float(hist_r.mean() * h)
            for lookback in (20, 60):
                row[f"momentum{lookback}_{h}d"] = float(np.log(price / s.iloc[i-lookback]) * h / lookback) if i >= lookback else np.nan
            row[f"kama_slope_{h}d"] = float(np.log(km.iloc[i] / km.iloc[i-10]) * h / 10) if i >= 10 and pd.notna(km.iloc[i-10]) and km.iloc[i-10] > 0 and pd.notna(km.iloc[i]) and km.iloc[i] > 0 else np.nan
            if i >= 20:
                # Prior 20 completed sessions; current close is not used to set channel bounds.
                upper, lower = s.iloc[i-20:i].max(), s.iloc[i-20:i].min()
                position = (price - lower) / (upper - lower) if upper > lower else 0.5
                sigma = float(vol20.iloc[i]) if pd.notna(vol20.iloc[i]) else 0.0
                row[f"donchian20_{h}d"] = float((position - 0.5) * 2 * sigma * np.sqrt(h))
            else:
                row[f"donchian20_{h}d"] = np.nan
        out.append(row)
    return pd.DataFrame(out)


def _balanced_accuracy(actual: pd.Series, predicted: pd.Series) -> float:
    actual_sign = np.sign(actual)
    pred_sign = np.sign(predicted)
    valid = pred_sign != 0
    actual_sign, pred_sign = actual_sign[valid], pred_sign[valid]
    if not len(actual_sign) or not (actual_sign > 0).any() or not (actual_sign < 0).any():
        return np.nan
    sensitivity = float((pred_sign[actual_sign > 0] > 0).mean())
    specificity = float((pred_sign[actual_sign < 0] < 0).mean())
    return (sensitivity + specificity) / 2


def evaluate_forecasts(close: pd.Series, forecasts: pd.DataFrame, ticker: str):
    s = close.dropna().astype(float).sort_index()
    s = s[np.isfinite(s) & (s > 0)]
    s = s[~s.index.duplicated(keep="last")]
    rows = []
    for _, f in forecasts.iterrows():
        date = pd.Timestamp(f["date"])
        loc = s.index.get_indexer([date])[0]
        if loc < 0:
            continue
        for h in HORIZONS:
            if loc + h >= len(s):
                continue
            actual = float(np.log(s.iloc[loc+h] / s.iloc[loc]))
            for col in [c for c in forecasts.columns if c.endswith(f"_{h}d")]:
                pred = f[col]
                if pd.notna(pred) and np.isfinite(float(pred)):
                    rows.append({"ticker": ticker, "date": date, "horizon": h, "model": col.rsplit(f"_{h}d", 1)[0], "prediction": float(pred), "actual": actual})
    detail = pd.DataFrame(rows)
    cols = ["ticker", "horizon", "model", "n", "mae", "rmse", "mae_zero_baseline", "mae_skill_vs_zero", "directional_accuracy", "balanced_accuracy", "directional_coverage", "correlation"]
    if detail.empty:
        return detail, pd.DataFrame(columns=cols)
    detail["abs_error"] = (detail.prediction - detail.actual).abs()
    detail["sq_error"] = (detail.prediction - detail.actual) ** 2
    # A zero forecast has no directional opinion: do not score it as a wrong call.
    detail["direction_hit"] = np.where(detail.prediction == 0, np.nan, (np.sign(detail.prediction) == np.sign(detail.actual)).astype(float))
    detail["direction_covered"] = (detail.prediction != 0).astype(float)
    records = []
    for (symbol, horizon, model), group in detail.groupby(["ticker", "horizon", "model"]):
        mae = float(group.abs_error.mean())
        zero_mae = float(group.actual.abs().mean())
        nonzero = group[group.prediction != 0]
        records.append({
            "ticker": symbol, "horizon": horizon, "model": model, "n": len(group),
            "mae": mae, "rmse": float(np.sqrt(group.sq_error.mean())),
            "mae_zero_baseline": zero_mae, "mae_skill_vs_zero": 1.0 - mae / zero_mae if zero_mae > 0 else np.nan,
            "directional_accuracy": float(nonzero.direction_hit.mean()) if len(nonzero) else np.nan,
            "balanced_accuracy": _balanced_accuracy(group.actual, group.prediction),
            "directional_coverage": float(group.direction_covered.mean()),
            "correlation": float(group.prediction.corr(group.actual)) if len(group) > 1 else np.nan,
        })
    return detail, pd.DataFrame(records, columns=cols)


def audit_price_series(
    close: pd.Series,
    return_threshold: float = 0.50,
    max_gap_days: int = 7,
) -> list[dict]:
    """Flag suspicious price jumps separately from multi-day history gaps."""
    s = close.dropna().astype(float).sort_index()
    s = s[np.isfinite(s) & (s > 0)]
    if s.index.has_duplicates:
        s = s[~s.index.duplicated(keep="last")]
    if len(s) < 2:
        return []
    dates = pd.Series(pd.to_datetime(s.index), index=s.index)
    gaps = dates.diff().dt.days
    returns = s.pct_change(fill_method=None)
    flags = []
    for i in range(1, len(s)):
        date = s.index[i]
        gap_days = int(gaps.iloc[i])
        if gap_days > max_gap_days:
            flags.append({
                "date": str(pd.Timestamp(date).date()),
                "daily_return": np.nan,
                "gap_days": gap_days,
                "flag": "calendar_gap_gt_7_days",
                "action": "REVIEW_MISSING_HISTORY; NOT_A_DAILY_RETURN",
            })
        elif pd.notna(returns.iloc[i]) and abs(float(returns.iloc[i])) >= return_threshold:
            flags.append({
                "date": str(pd.Timestamp(date).date()),
                "daily_return": float(returns.iloc[i]),
                "gap_days": gap_days,
                "flag": "absolute_daily_return_ge_50pct",
                "action": "REVIEW_PROVIDER_OR_CORPORATE_ACTION; NOT_AUTO_CORRECTED",
            })
    return flags


def classify_data_quality(flags: list[dict], bars: int, min_history: int = 253, severe_gap_days: int = 90) -> tuple[str, str, bool]:
    """Separate price anomalies, ordinary gaps, severe gaps and short histories."""
    jumps = [f for f in flags if f.get("flag") == "absolute_daily_return_ge_50pct"]
    gaps = [f for f in flags if f.get("flag") == "calendar_gap_gt_7_days"]
    max_gap = max((int(f.get("gap_days", 0)) for f in gaps), default=0)
    if jumps:
        return "data_quality_review", "blocked_price_anomaly", False
    if max_gap > severe_gap_days:
        return "data_quality_review", "blocked_severe_gap", False
    if bars < min_history:
        return "insufficient_history", "insufficient_history", False
    if gaps:
        return "downloaded_with_gaps", "warning_gaps", True
    return "downloaded", "pass", True


def resolve_yahoo_symbol(ticker: str, venue: str) -> str | None:
    """Map a registry ticker and exchange to its Yahoo Finance suffix."""
    ticker = str(ticker or "").strip()
    venue = str(venue or "").strip().lower()
    if not ticker or ticker.lower() == "nan":
        return None
    if "." in ticker:
        return ticker
    if "borsa italiana" in venue or "euronext milan" in venue:
        return ticker + ".MI"
    if "xetra" in venue:
        return ticker + ".DE"
    if "euronext paris" in venue:
        return ticker + ".PA"
    return None
