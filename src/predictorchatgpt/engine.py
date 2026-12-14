from __future__ import annotations
import numpy as np
import pandas as pd
HORIZONS = (10, 20)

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

def forecast_frame(close: pd.Series, min_history: int = 252) -> pd.DataFrame:
    s = close.dropna().astype(float).sort_index()
    if s.index.has_duplicates:
        s = s[~s.index.duplicated(keep="last")]
    logret = np.log(s / s.shift(1))
    km, vol20 = kama(s), logret.rolling(20).std()
    out = []
    for i in range(min_history, len(s)):
        date, price = s.index[i], s.iloc[i]
        hist_r = logret.iloc[:i + 1].dropna()
        if len(hist_r) < min_history - 1 or not np.isfinite(price) or price <= 0:
            continue
        row = {"date": date, "close": price}
        for h in HORIZONS:
            row[f"zero_{h}d"] = 0.0
            row[f"historical_mean_{h}d"] = float(hist_r.mean() * h)
            for lookback in (20, 60):
                row[f"momentum{lookback}_{h}d"] = float(np.log(price / s.iloc[i-lookback]) * h / lookback) if i >= lookback else np.nan
            row[f"kama_slope_{h}d"] = float(np.log(km.iloc[i] / km.iloc[i-10]) * h / 10) if i >= 10 and pd.notna(km.iloc[i-10]) and km.iloc[i-10] > 0 and pd.notna(km.iloc[i]) and km.iloc[i] > 0 else np.nan
            if i >= 20:
                upper, lower = s.iloc[i-20:i].max(), s.iloc[i-20:i].min()
                position = (price - lower) / (upper - lower) if upper > lower else 0.5
                sigma = float(vol20.iloc[i]) if pd.notna(vol20.iloc[i]) else 0.0
                row[f"donchian20_{h}d"] = float((position - 0.5) * 2 * sigma * np.sqrt(h))
            else:
                row[f"donchian20_{h}d"] = np.nan
        out.append(row)
    return pd.DataFrame(out)

def evaluate_forecasts(close: pd.Series, forecasts: pd.DataFrame, ticker: str):
    s = close.dropna().astype(float).sort_index()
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
    cols = ["ticker", "horizon", "model", "n", "mae", "rmse", "directional_accuracy", "correlation"]
    if detail.empty:
        return detail, pd.DataFrame(columns=cols)
    detail["abs_error"] = (detail.prediction - detail.actual).abs()
    detail["sq_error"] = (detail.prediction - detail.actual) ** 2
    detail["direction_hit"] = (np.sign(detail.prediction) == np.sign(detail.actual)).astype(float)
    metrics = detail.groupby(["ticker", "horizon", "model"], as_index=False).agg(n=("actual", "size"), mae=("abs_error", "mean"), rmse=("sq_error", lambda x: float(np.sqrt(x.mean()))), directional_accuracy=("direction_hit", "mean"), correlation=("prediction", lambda x: float(x.corr(detail.loc[x.index, "actual"])) if len(x) > 1 else np.nan))
    return detail, metrics
