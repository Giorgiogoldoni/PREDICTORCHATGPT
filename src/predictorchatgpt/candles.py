from __future__ import annotations

import numpy as np
import pandas as pd


def normalize_adjusted_ohlcv(raw: pd.DataFrame) -> pd.DataFrame:
    """Flatten yfinance single-symbol columns and retain adjusted OHLCV fields."""
    if raw is None or raw.empty:
        return pd.DataFrame(columns=["Open", "High", "Low", "Close", "Volume"])
    available = set(raw.columns.get_level_values(0)) if isinstance(raw.columns, pd.MultiIndex) else set(raw.columns)
    out = pd.DataFrame(index=raw.index)
    for field in ("Open", "High", "Low", "Close", "Volume"):
        if field not in available:
            continue
        values = raw[field]
        if isinstance(values, pd.DataFrame):
            values = values.iloc[:, 0]
        out[field] = pd.to_numeric(values, errors="coerce")
    if "Close" in out:
        out = out.dropna(subset=["Close"])
        out = out[np.isfinite(out["Close"]) & (out["Close"] > 0)]
    return out[~out.index.duplicated(keep="last")].sort_index()


def clean_positive_ohlc(ohlc: pd.DataFrame) -> pd.DataFrame:
    """Keep only complete, finite, strictly positive OHLC bars; bad bars are not signals."""
    required = ["Open", "High", "Low", "Close"]
    if not set(required).issubset(ohlc.columns):
        raise ValueError(f"OHLC fields required: {required}")
    x = ohlc[required].apply(pd.to_numeric, errors="coerce").astype(float)
    valid = np.isfinite(x).all(axis=1) & (x > 0).all(axis=1)
    return x.loc[valid].copy()


def heikin_ashi(ohlc: pd.DataFrame) -> pd.DataFrame:
    x = clean_positive_ohlc(ohlc)
    ha_close = (x["Open"] + x["High"] + x["Low"] + x["Close"]) / 4.0
    ha_open = pd.Series(np.nan, index=x.index, dtype=float)
    if len(x):
        ha_open.iloc[0] = (x["Open"].iloc[0] + x["Close"].iloc[0]) / 2.0
        for i in range(1, len(x)):
            ha_open.iloc[i] = (ha_open.iloc[i-1] + ha_close.iloc[i-1]) / 2.0
    return pd.DataFrame({
        "open": ha_open,
        "high": pd.concat([x["High"], ha_open, ha_close], axis=1).max(axis=1),
        "low": pd.concat([x["Low"], ha_open, ha_close], axis=1).min(axis=1),
        "close": ha_close,
    }, index=x.index)


def tillson_t3(series: pd.Series, length: int = 5, volume_factor: float = 0.7) -> pd.Series:
    if length < 1 or not 0.0 <= volume_factor <= 1.0:
        raise ValueError("length must be positive and volume_factor between 0 and 1")
    x = pd.to_numeric(series, errors="coerce").astype(float)
    e1 = x.ewm(span=length, adjust=False, min_periods=1).mean()
    e2 = e1.ewm(span=length, adjust=False, min_periods=1).mean()
    e3 = e2.ewm(span=length, adjust=False, min_periods=1).mean()
    e4 = e3.ewm(span=length, adjust=False, min_periods=1).mean()
    e5 = e4.ewm(span=length, adjust=False, min_periods=1).mean()
    e6 = e5.ewm(span=length, adjust=False, min_periods=1).mean()
    v = float(volume_factor)
    c1 = -(v ** 3)
    c2 = 3 * v ** 2 + 3 * v ** 3
    c3 = -6 * v ** 2 - 3 * v - 3 * v ** 3
    c4 = 1 + 3 * v + 3 * v ** 2 + v ** 3
    return c1 * e6 + c2 * e5 + c3 * e4 + c4 * e3


def ha_t3_state(ohlc: pd.DataFrame, length: int = 5, volume_factor: float = 0.7,
                slope_window: int = 5) -> int:
    """Bullish if HA close > T3 and T3 rises; bearish for the inverse; else neutral."""
    x = clean_positive_ohlc(ohlc)
    if len(x) < max(30, length + slope_window + 2):
        return 0
    ha = heikin_ashi(x)
    line = tillson_t3(ha["close"], length=length, volume_factor=volume_factor)
    if not np.isfinite(line.iloc[-1]) or not np.isfinite(line.iloc[-1-slope_window]):
        return 0
    bullish = ha["close"].iloc[-1] > line.iloc[-1] and line.iloc[-1] > line.iloc[-1-slope_window]
    bearish = ha["close"].iloc[-1] < line.iloc[-1] and line.iloc[-1] < line.iloc[-1-slope_window]
    return 1 if bullish else (-1 if bearish else 0)
