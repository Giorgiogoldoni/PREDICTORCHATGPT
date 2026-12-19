from __future__ import annotations

from pathlib import Path
import numpy as np
import pandas as pd

from predictorchatgpt.engine import kama

PERIODS = tuple(range(5, 100, 5))
HORIZONS = (1, 3, 5, 10, 20)
ELIGIBLE_STATUSES = {"downloaded", "downloaded_with_gaps"}


def eligible_price_paths(prices_dir: Path, coverage_path: Path) -> list[Path]:
    """Fail closed: only screen ETF histories accepted by the main data audit."""
    if not coverage_path.exists():
        raise FileNotFoundError(f"Required data-quality report not found: {coverage_path}")
    coverage = pd.read_csv(coverage_path).fillna("")
    required = {"yahoo_symbol", "status"}
    if not required.issubset(coverage.columns):
        raise ValueError(f"Coverage report must contain columns: {sorted(required)}")
    eligible = set(
        coverage.loc[coverage["status"].isin(ELIGIBLE_STATUSES), "yahoo_symbol"].astype(str)
    )
    return [
        path for path in sorted(prices_dir.glob("*.csv"))
        if path.stem.replace("_", ".") in eligible
    ]


def analyze_ticker(path: Path) -> pd.DataFrame:
    ticker = path.stem.replace("_", ".")
    frame = pd.read_csv(path, parse_dates=["Date"])
    close = pd.to_numeric(frame.set_index("Date")["Close"], errors="coerce").dropna()
    close = close[(np.isfinite(close)) & (close > 0)].sort_index()
    close = close[~close.index.duplicated(keep="last")]
    if len(close) < 260:
        return pd.DataFrame()

    lines = pd.DataFrame({p: kama(close, er_window=p) for p in PERIODS})
    reference = kama(close, er_window=100)
    width = np.log(lines.max(axis=1) / lines.min(axis=1))
    # The peak is timestamped only after the first contraction is observable.
    peak = (width.shift(1) > width.shift(2)) & (width.shift(1) >= width)
    contracting = width < width.shift(1)
    event = peak & contracting & width.shift(1).notna()

    chosen = []
    last = -10_000
    for i, flag in enumerate(event.fillna(False).to_numpy()):
        if flag and i - last >= 5:
            chosen.append(i)
            last = i

    rows = []
    for i in chosen:
        direction = int(np.sign(reference.iloc[i] - reference.iloc[max(0, i - 5)]))
        if direction == 0 and i >= 5:
            # Fallback uses median 5-session slope across KAMA components.
            component_slopes = np.log(lines.iloc[i] / lines.iloc[i - 5])
            direction = int(np.sign(component_slopes.median()))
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
    paths = eligible_price_paths(root / "data/prices", out / "data_coverage.csv")
    parts = [analyze_ticker(path) for path in paths]
    events = pd.concat([p for p in parts if not p.empty], ignore_index=True) if any(not p.empty for p in parts) else pd.DataFrame()
    events.to_csv(out / "kama_cloud_exhaustion_events.csv", index=False)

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
                    "mean_trend_signed_return": valid[signed].mean() if signed in valid else np.nan,
                    "trend_follow_rate": (valid[signed] > 0).mean() if signed in valid else np.nan,
                    "mean_cloud_width": valid.cloud_width.mean(),
                })
    pd.DataFrame(summary).to_csv(out / "kama_cloud_exhaustion_summary.csv", index=False)
    excluded = len(list((root / "data/prices").glob("*.csv"))) - len(paths)
    print(f"Eligible ETF histories: {len(paths)} | excluded by data-quality gate: {excluded}")
    print(pd.DataFrame(summary).to_string(index=False) if summary else "No confirmed cloud contraction events")


if __name__ == "__main__":
    main()
