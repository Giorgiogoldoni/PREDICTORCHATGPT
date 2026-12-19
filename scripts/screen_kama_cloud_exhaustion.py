from __future__ import annotations

from pathlib import Path
import numpy as np
import pandas as pd

from predictorchatgpt.engine import kama

PERIODS = tuple(range(5, 100, 5))
HORIZONS = (1, 3, 5, 10, 20)


def analyze_ticker(path: Path) -> pd.DataFrame:
    ticker = path.stem.replace("_", ".")
    frame = pd.read_csv(path, parse_dates=["Date"])
    close = pd.to_numeric(frame.set_index("Date")["Close"], errors="coerce").dropna()
    close = close[(np.isfinite(close)) & (close > 0)].sort_index()
    close = close[~close.index.duplicated(keep="last")]
    if len(close) < 260:
        return pd.DataFrame()

    lines = pd.DataFrame({p: kama(close, er_window=p) for p in PERIODS})
    # Cloud width is the percentage distance between the upper and lower KAMA envelopes.
    width = np.log(lines.max(axis=1) / lines.min(axis=1))
    reference = kama(close, er_window=100)\n    # A local expansion peak is confirmed only on the first subsequent contraction.
    # This avoids using future observations to timestamp the actionable event.
    peak = (width.shift(1) > width.shift(2)) & (width.shift(1) >= width)
    contracting = width < width.shift(1)
    event = peak & contracting & width.shift(1).notna()
    # Suppress clustered triggers: retain the first event, then wait 5 sessions.
    chosen = []
    last = -10_000
    for i, flag in enumerate(event.fillna(False).to_numpy()):
        if flag and i - last >= 5:
            chosen.append(i)
            last = i

    rows = []
    for i in chosen:
        # Use the cloud direction as it was observable at the event close.
        ref = kama(close, er_window=100)
        direction = int(np.sign(ref.iloc[i] - ref.iloc[max(0, i - 5)]))
        if direction == 0:
            direction = int(np.sign(lines.iloc[i].diff(axis=1).median())) if i else 0
        row = {
            "ticker": ticker, "date": close.index[i].date().isoformat(),
            "direction": direction, "cloud_width": float(width.iloc[i]),
            "peak_width": float(width.iloc[i - 1]),
            "contraction_from_peak": float(width.iloc[i] / width.iloc[i - 1] - 1),
            "width_percentile_252": float((width.iloc[max(0, i-252):i+1] <= width.iloc[i]).mean()),
        }
        for h in HORIZONS:
            if i + h < len(close):
                ret = float(np.log(close.iloc[i+h] / close.iloc[i]))
                row[f"return_{h}d"] = ret
                row[f"trend_signed_{h}d"] = ret * direction if direction else np.nan
        rows.append(row)
    return pd.DataFrame(rows)


def main() -> None:
    root = Path(__file__).resolve().parents[1]
    out = root / "reports"
    out.mkdir(exist_ok=True)
    parts = [analyze_ticker(p) for p in sorted((root / "data/prices").glob("*.csv"))]
    events = pd.concat([p for p in parts if not p.empty], ignore_index=True) if any(not p.empty for p in parts) else pd.DataFrame()
    events.to_csv(out / "kama_cloud_exhaustion_events.csv", index=False)
    summary = []
    if not events.empty:
        for side, group in [("all", events), ("bullish_cloud", events[events.direction > 0]), ("bearish_cloud", events[events.direction < 0]), ("direction_neutral", events[events.direction == 0])]:
            for h in HORIZONS:
                col = f"return_{h}d"
                signed = f"trend_signed_{h}d"
                valid = group.dropna(subset=[col])
                if valid.empty:
                    continue
                summary.append({
                    "sample": side, "horizon": h, "events": len(valid),
                    "mean_return": valid[col].mean(), "median_return": valid[col].median(),
                    "positive_return_rate": (valid[col] > 0).mean(),
                    "mean_trend_signed_return": valid[signed].mean() if signed in valid else np.nan,
                    "trend_follow_rate": (valid[signed] > 0).mean() if signed in valid else np.nan,
                    "mean_cloud_width": valid.cloud_width.mean(),
                })
    pd.DataFrame(summary).to_csv(out / "kama_cloud_exhaustion_summary.csv", index=False)
    print(pd.DataFrame(summary).to_string(index=False) if summary else "No confirmed cloud contraction events")


if __name__ == "__main__":
    main()
