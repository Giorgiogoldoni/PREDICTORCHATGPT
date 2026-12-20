from __future__ import annotations

from pathlib import Path
import numpy as np
import pandas as pd

from predictorchatgpt.engine import kama
from predictorchatgpt.data_quality import eligible_price_paths

PERIODS = tuple(range(5, 100, 5))
HORIZONS = (1, 3, 5, 10, 20)
MATCH_WINDOW = 126
MATCH_TOLERANCE = 0.20
CONTROL_EVENT_BUFFER = 20


def _percentile(series: pd.Series, window: int = 252) -> pd.Series:
    return series.rolling(window, min_periods=60).apply(
        lambda x: float((x <= x[-1]).mean()), raw=True
    )


def analyze_ticker(path: Path) -> tuple[pd.DataFrame, pd.DataFrame]:
    ticker = path.stem.replace("_", ".")
    frame = pd.read_csv(path, parse_dates=["Date"])
    close = pd.to_numeric(frame.set_index("Date")["Close"], errors="coerce").dropna()
    close = close[(np.isfinite(close)) & (close > 0)].sort_index()
    close = close[~close.index.duplicated(keep="last")]
    if len(close) < 260:
        return pd.DataFrame(), pd.DataFrame()

    lines = pd.DataFrame({p: kama(close, er_window=p) for p in PERIODS})
    reference = kama(close, er_window=100)
    width = np.log(lines.max(axis=1) / lines.min(axis=1))
    width_pct = _percentile(width)
    logret = np.log(close).diff()
    vol = logret.rolling(20, min_periods=15).std() * np.sqrt(252)
    vol_pct = _percentile(vol)
    direction = np.sign(reference - reference.shift(5))
    component_slope = np.log(lines / lines.shift(5)).median(axis=1)
    direction = direction.where(direction != 0, np.sign(component_slope)).fillna(0).astype(int)

    peak = (width.shift(1) > width.shift(2)) & (width.shift(1) >= width)
    contracting = width < width.shift(1)
    event_flag = (peak & contracting & width.shift(1).notna()).fillna(False)
    event_indices = []
    last = -10_000
    for i, flag in enumerate(event_flag.to_numpy()):
        if flag and i - last >= 5:
            event_indices.append(i)
            last = i

    rows = []
    for i in event_indices:
        row = {
            "ticker": ticker, "date": close.index[i].date().isoformat(),
            "direction": int(direction.iloc[i]), "cloud_width": float(width.iloc[i]),
            "peak_width": float(width.iloc[i - 1]),
            "contraction_from_peak": float(width.iloc[i] / width.iloc[i - 1] - 1),
            "width_percentile_252": float(width_pct.iloc[i]) if pd.notna(width_pct.iloc[i]) else np.nan,
            "volatility_percentile_252": float(vol_pct.iloc[i]) if pd.notna(vol_pct.iloc[i]) else np.nan,
        }
        for h in HORIZONS:
            if i + h < len(close):
                ret = float(np.log(close.iloc[i+h] / close.iloc[i]))
                row[f"return_{h}d"] = ret
                row[f"trend_signed_{h}d"] = ret * int(direction.iloc[i]) if direction.iloc[i] else np.nan
        rows.append(row)
    events = pd.DataFrame(rows)

    # Controls use only information available at the origin date.
    # Match same ETF and trend direction, plus cloud-width and volatility percentiles.
    # No control is reused; controls are not event dates and are 20 sessions from events.
    pairs = []
    used_controls: set[int] = set()
    event_set = set(event_indices)
    for event_i in event_indices:
        # Require a complete 20-session forward window for every matched pair.
        if event_i + max(HORIZONS) >= len(close):
            continue
        d = int(direction.iloc[event_i])
        wp, vp = width_pct.iloc[event_i], vol_pct.iloc[event_i]
        if d == 0 or pd.isna(wp) or pd.isna(vp):
            continue
        # Strictly historical controls only: a control must precede the event.
        # This prevents future-date matching from leaking information into a live decision.
        lo, hi = max(260, event_i - MATCH_WINDOW), event_i - CONTROL_EVENT_BUFFER
        candidates = []
        for j in range(lo, hi):
            if j in used_controls or j in event_set or abs(j - event_i) <= CONTROL_EVENT_BUFFER:
                continue
            if int(direction.iloc[j]) != d or pd.isna(width_pct.iloc[j]) or pd.isna(vol_pct.iloc[j]):
                continue
            dw = abs(float(width_pct.iloc[j]) - float(wp))
            dv = abs(float(vol_pct.iloc[j]) - float(vp))
            if dw > MATCH_TOLERANCE or dv > MATCH_TOLERANCE:
                continue
            score = dw + dv + 0.10 * abs(j - event_i) / MATCH_WINDOW
            candidates.append((score, j, dw, dv))
        if not candidates:
            continue
        _, control_i, dw, dv = min(candidates)
        used_controls.add(control_i)
        base = {
            "ticker": ticker,
            "event_date": close.index[event_i].date().isoformat(),
            "control_date": close.index[control_i].date().isoformat(),
            "direction": d,
            "width_percentile_diff": dw,
            "volatility_percentile_diff": dv,
            "event_width_percentile": float(wp),
            "control_width_percentile": float(width_pct.iloc[control_i]),
            "event_volatility_percentile": float(vp),
            "control_volatility_percentile": float(vol_pct.iloc[control_i]),
        }
        for h in HORIZONS:
            er = float(np.log(close.iloc[event_i+h] / close.iloc[event_i]))
            cr = float(np.log(close.iloc[control_i+h] / close.iloc[control_i]))
            base[f"event_return_{h}d"] = er
            base[f"control_return_{h}d"] = cr
            base[f"event_signed_{h}d"] = er * d
            base[f"control_signed_{h}d"] = cr * d
            base[f"excess_raw_{h}d"] = er - cr
            base[f"excess_signed_{h}d"] = (er - cr) * d
        pairs.append(base)
    return events, pd.DataFrame(pairs)


def _cluster_bootstrap_ci(pairs: pd.DataFrame, column: str, seed: int = 42) -> tuple[float, float]:
    grouped = {k: g[column].dropna().to_numpy() for k, g in pairs.groupby("ticker")}
    grouped = {k: v for k, v in grouped.items() if len(v)}
    if not grouped:
        return np.nan, np.nan
    keys = list(grouped)
    rng = np.random.default_rng(seed)
    estimates = []
    for _ in range(2000):
        sampled = rng.choice(keys, size=len(keys), replace=True)
        values = np.concatenate([grouped[k] for k in sampled])
        estimates.append(float(np.mean(values)))
    return tuple(np.quantile(estimates, [0.025, 0.975]))


def main() -> None:
    root = Path(__file__).resolve().parents[1]
    out = root / "reports"
    out.mkdir(exist_ok=True)
    paths = eligible_price_paths(root / "data/prices", out / "data_coverage.csv")
    results = [analyze_ticker(path) for path in paths]
    event_parts = [x[0] for x in results if not x[0].empty]
    pair_parts = [x[1] for x in results if not x[1].empty]
    events = pd.concat(event_parts, ignore_index=True) if event_parts else pd.DataFrame()
    pairs = pd.concat(pair_parts, ignore_index=True) if pair_parts else pd.DataFrame()
    events.to_csv(out / "kama_cloud_exhaustion_events.csv", index=False)
    pairs.to_csv(out / "kama_cloud_matched_pairs.csv", index=False)

    summary = []
    if not events.empty:
        for side, group in [
            ("all", events), ("bullish_cloud", events[events.direction > 0]),
            ("bearish_cloud", events[events.direction < 0]),
            ("direction_neutral", events[events.direction == 0]),
        ]:
            for h in HORIZONS:
                col, signed = f"return_{h}d", f"trend_signed_{h}d"
                valid = group.dropna(subset=[col])
                if valid.empty:
                    continue
                summary.append({
                    "sample": side, "horizon": h, "events": len(valid),
                    "mean_return": valid[col].mean(), "median_return": valid[col].median(),
                    "positive_return_rate": (valid[col] > 0).mean(),
                    "mean_trend_signed_return": valid[signed].mean(),
                    "trend_follow_rate": (valid[signed] > 0).mean(),
                    "mean_cloud_width": valid.cloud_width.mean(),
                })
    pd.DataFrame(summary).to_csv(out / "kama_cloud_exhaustion_summary.csv", index=False)

    matched_summary = []
    if not pairs.empty:
        for side, group in [
            ("all", pairs), ("bullish_cloud", pairs[pairs.direction > 0]),
            ("bearish_cloud", pairs[pairs.direction < 0]),
        ]:
            for h in HORIZONS:
                for measure in ("raw", "signed"):
                    col = f"excess_{measure}_{h}d"
                    valid = group.dropna(subset=[col])
                    if valid.empty:
                        continue
                    lo, hi = _cluster_bootstrap_ci(valid, col)
                    suffix = "return" if measure == "raw" else "signed"
                    matched_summary.append({
                        "sample": side, "horizon": h, "measure": measure,
                        "matched_pairs": len(valid), "etfs": valid.ticker.nunique(),
                        "mean_event": valid[f"event_{suffix}_{h}d"].mean(),
                        "mean_control": valid[f"control_{suffix}_{h}d"].mean(),
                        "mean_excess": valid[col].mean(),
                        "median_excess": valid[col].median(),
                        "positive_excess_rate": (valid[col] > 0).mean(),
                        "cluster_bootstrap_ci_low": lo, "cluster_bootstrap_ci_high": hi,
                    })
    pd.DataFrame(matched_summary).to_csv(out / "kama_cloud_matched_summary.csv", index=False)

    excluded = len(list((root / "data/prices").glob("*.csv"))) - len(paths)
    print(f"Eligible ETF histories: {len(paths)} | excluded by data-quality gate: {excluded}")
    print(f"Events: {len(events)} | matched pairs: {len(pairs)} | matched ETFs: {pairs.ticker.nunique() if not pairs.empty else 0}")
    print(pd.DataFrame(matched_summary).to_string(index=False) if matched_summary else "No matched-control sample")
    print(pd.DataFrame(summary).to_string(index=False) if summary else "No confirmed cloud contraction events")


if __name__ == "__main__":
    main()
