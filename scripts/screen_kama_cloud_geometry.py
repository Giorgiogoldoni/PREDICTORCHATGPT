from __future__ import annotations

"""KAMA Cloud geometry diagnostic: slope, acceleration and width dynamics.

Purely diagnostic, separate from the staged 50/50 strategy. Features are
measured at close t; forward returns start at close t and end at t+h.
Chronological first 70% is calibration, final 30% is untouched holdout.
"""

from pathlib import Path
import numpy as np
import pandas as pd

from predictorchatgpt.engine import kama
from predictorchatgpt.data_quality import eligible_price_paths

PERIODS = tuple(range(5, 100, 5))
WINDOWS = (3, 5, 10, 20)
HORIZONS = (5, 10, 20, 40)
MIN_BARS = 320


def cloud_geometry(frame: pd.DataFrame) -> pd.DataFrame:
    required = {"Open", "High", "Low", "Close"}
    if not required.issubset(frame.columns):
        raise ValueError(f"OHLC columns required: {sorted(required)}")
    x = frame.copy()
    x.index = pd.to_datetime(x.index)
    x = x.sort_index()
    x = x[~x.index.duplicated(keep="last")]
    for col in required:
        x[col] = pd.to_numeric(x[col], errors="coerce")
    x = x.dropna(subset=["Open", "High", "Low", "Close"])
    x = x[(x[list(required)] > 0).all(axis=1)]
    close = x.Close.astype(float)
    if len(close) < MIN_BARS:
        return pd.DataFrame(index=x.index)

    cloud = pd.DataFrame({p: kama(close, er_window=p) for p in PERIODS})
    log_cloud = np.log(cloud)
    center = log_cloud.mean(axis=1)
    upper = log_cloud.max(axis=1)
    lower = log_cloud.min(axis=1)
    width = upper - lower
    out = pd.DataFrame(index=x.index)
    out["close"] = close
    out["cloud_center"] = center
    out["cloud_width"] = width
    out["cloud_colour_breadth"] = np.sign(log_cloud.diff(5)).mean(axis=1)
    out["cloud_green"] = (out.cloud_colour_breadth >= 0.60).astype(int)
    out["cloud_red"] = (out.cloud_colour_breadth <= -0.60).astype(int)
    out["width_peak_confirmed"] = (
        (width.shift(1) > width.shift(2)) & (width < width.shift(1))
    ).fillna(False).astype(int)

    for w in WINDOWS:
        # Log percentage slope per session, comparable across ETFs.
        center_slope = (center - center.shift(w)) / w
        upper_slope = (upper - upper.shift(w)) / w
        lower_slope = (lower - lower.shift(w)) / w
        out[f"slope_center_{w}"] = center_slope
        out[f"slope_upper_{w}"] = upper_slope
        out[f"slope_lower_{w}"] = lower_slope
        out[f"accel_center_{w}"] = (center_slope - center_slope.shift(w)) / w
        out[f"accel_upper_{w}"] = (upper_slope - upper_slope.shift(w)) / w
        out[f"accel_lower_{w}"] = (lower_slope - lower_slope.shift(w)) / w
        out[f"width_change_{w}"] = (width - width.shift(w)) / w
        out[f"width_accel_{w}"] = (
            out[f"width_change_{w}"] - out[f"width_change_{w}"].shift(w)
        ) / w

    # Age of the most recently confirmed width peak; zero on the confirmation bar.
    peak = out.width_peak_confirmed.eq(1)
    peak_group = peak.cumsum()
    age = pd.Series(np.nan, index=out.index, dtype=float)
    for _, idx in out.groupby(peak_group).groups.items():
        positions = out.index.get_indexer(idx)
        if len(positions) and peak.iloc[positions[0]]:
            age.iloc[positions] = np.arange(len(positions), dtype=float)
    out["sessions_since_width_peak"] = age

    log_close = np.log(close)
    for h in HORIZONS:
        out[f"forward_return_{h}"] = log_close.shift(-h) - log_close
    return out


def _metrics(group: pd.DataFrame, feature: str, target: str) -> dict:
    z = group[[feature, target]].replace([np.inf, -np.inf], np.nan).dropna()
    if len(z) < 30:
        return {"n": len(z), "spearman": np.nan, "directional_accuracy": np.nan,
                "top_minus_bottom_quintile": np.nan, "feature_positive_mean_return": np.nan}
    corr = z[feature].rank(method="average").corr(z[target].rank(method="average"))
    pred_sign = np.sign(z[feature])
    actual_sign = np.sign(z[target])
    covered = pred_sign != 0
    hit = float((pred_sign[covered] == actual_sign[covered]).mean()) if covered.any() else np.nan
    try:
        bins = pd.qcut(z[feature].rank(method="first"), 5, labels=False)
        means = z.groupby(bins, observed=True)[target].mean()
        spread = float(means.iloc[-1] - means.iloc[0]) if len(means) == 5 else np.nan
    except ValueError:
        spread = np.nan
    pos = z.loc[z[feature] > 0, target]
    return {"n": len(z), "spearman": float(corr),
            "directional_accuracy": hit,
            "top_minus_bottom_quintile": spread,
            "feature_positive_mean_return": float(pos.mean()) if len(pos) else np.nan}


def main() -> None:
    root = Path(__file__).resolve().parents[1]
    reports, prices = root / "reports", root / "data/prices"
    reports.mkdir(exist_ok=True)
    paths = eligible_price_paths(prices, reports / "data_coverage.csv")
    parts = []
    for path in paths:
        ticker = path.stem.replace("_", ".")
        frame = pd.read_csv(path, index_col=0, parse_dates=True)
        if not {"Open", "High", "Low", "Close"}.issubset(frame.columns):
            continue
        geom = cloud_geometry(frame)
        if geom.empty:
            continue
        geom["ticker"] = ticker
        parts.append(geom.reset_index(names="date"))

    if not parts:
        raise RuntimeError("No eligible ETF price histories for KAMA Cloud geometry test")
    data = pd.concat(parts, ignore_index=True)
    feature_cols = [
        f"{kind}_{edge}_{w}" for w in WINDOWS
        for kind, edge in (("slope", "center"), ("slope", "upper"), ("slope", "lower"),
                           ("accel", "center"), ("accel", "upper"), ("accel", "lower"),
                           ("width_change", ""), ("width_accel", ""))
    ]
    feature_cols = [c.replace("__", "_").rstrip("_") for c in feature_cols]
    feature_cols += ["sessions_since_width_peak", "cloud_colour_breadth"]
    rows = []
    for ticker, g in data.groupby("ticker"):
        g = g.sort_values("date").reset_index(drop=True)
        split = int(len(g) * 0.70)
        max_h = max(HORIZONS)
        # Exclude boundary observations whose forward labels would cross into
        # the other chronological partition.
        calibration = g.iloc[:max(split - max_h, 0)]
        holdout = g.iloc[split:max(len(g) - max_h, split)]
        for sample, part in (("calibration_70pct", calibration), ("holdout_30pct", holdout)):
            for feature in feature_cols:
                if feature not in part:
                    continue
                for h in HORIZONS:
                    target = f"forward_return_{h}"
                    m = _metrics(part, feature, target)
                    rows.append({"ticker": ticker, "sample": sample, "feature": feature,
                                 "horizon": h, **m})
    detail = pd.DataFrame(rows)
    detail.to_csv(reports / "kama_cloud_geometry_by_etf.csv", index=False)

    summary = (detail.groupby(["sample", "feature", "horizon"], as_index=False)
               .agg(etfs=("ticker", "nunique"), observations=("n", "sum"),
                    median_spearman=("spearman", "median"),
                    mean_spearman=("spearman", "mean"),
                    median_directional_accuracy=("directional_accuracy", "median"),
                    median_quintile_spread=("top_minus_bottom_quintile", "median"),
                    median_positive_feature_return=("feature_positive_mean_return", "median")))
    summary.to_csv(reports / "kama_cloud_geometry_summary.csv", index=False)

    hold = summary[summary["sample"] == "holdout_30pct"].copy()
    hold = hold.sort_values(["horizon", "median_spearman"], ascending=[True, False])
    with (reports / "KAMA_CLOUD_GEOMETRY.md").open("w") as f:
        f.write("# KAMA Cloud geometry diagnostic\n\n")
        f.write("Exploratory diagnostic, separate from the 50/50 strategy. Features are known at close t; ")
        f.write("targets are close-to-close log returns over the next 5/10/20/40 sessions. ")
        f.write("Each ETF is split chronologically: first 70% calibration, final 30% holdout. ")
        f.write("The holdout is not used to tune thresholds. No overlapping-window correction or ")
        f.write("multiple-testing adjustment is applied, so findings are hypothesis-generating only.\n\n")
        f.write(f"- Eligible price histories: {data.ticker.nunique()}\n")
        f.write(f"- ETF observations: {len(data):,}\n")
        f.write("- Cloud centre/edges: mean/max/min of log KAMA(5..95).\n")
        f.write("- Slope: log-cloud change per session over 3/5/10/20 sessions.\n")
        f.write("- Acceleration: change in slope per session over the same window.\n")
        f.write("- Width dynamics: log-width change and its acceleration.\n")
        f.write("- Width peak age: sessions since the first confirmed narrowing close after a local width maximum.\n\n")
        f.write("## Holdout ranking by horizon\n\n")
        f.write(hold.head(40).to_string(index=False, float_format=lambda v: f"{v:.5f}"))
        f.write("\n\n## Interpretation cautions\n\n")
        f.write("A positive Spearman correlation or quintile spread is not by itself a tradable edge. ")
        f.write("Overlapping forward returns create dependence; ETFs are correlated; testing many ")
        f.write("features/horizons inflates false discoveries. Require consistency across ETFs, ")
        f.write("subperiods, costs and a frozen prospective ledger before changing any entry/exit rule.\n")
    print(f"Eligible ETF histories: {data.ticker.nunique()}")
    print(hold.head(20).to_string(index=False))


if __name__ == "__main__":
    main()
