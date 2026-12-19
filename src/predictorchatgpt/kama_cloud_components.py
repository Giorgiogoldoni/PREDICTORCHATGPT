from __future__ import annotations

from pathlib import Path

import numpy as np
import pandas as pd

from predictorchatgpt.engine import kama
from predictorchatgpt.kama_screen import candidate_metrics, regime_direction_summary

# The visual cloud uses 19 component KAMAs spanning 5..95, with KAMA(100)
# as its central/reference line. Keep each component separately auditable.
CLOUD_PERIODS = tuple(range(5, 100, 5))
REFERENCE_PERIOD = 100
SLOPE_LOOKBACK = 5


def build_cloud_component_candidates(walkforward: pd.DataFrame, prices_dir: Path) -> pd.DataFrame:
    base = walkforward[["ticker", "date", "horizon", "actual", "category", "isin"]].drop_duplicates(
        ["ticker", "date", "horizon"]
    ).copy()
    base["date"] = pd.to_datetime(base["date"])
    frames: list[pd.DataFrame] = []

    for ticker, group in base.groupby("ticker"):
        path = prices_dir / f"{str(ticker).replace('.', '_')}.csv"
        if not path.exists():
            continue
        prices = pd.read_csv(path, parse_dates=["Date"]).set_index("Date")["Close"].astype(float)
        prices = prices.sort_index()
        prices = prices[~prices.index.duplicated(keep="last")]
        prices = prices[np.isfinite(prices) & (prices > 0)]
        dates = pd.DatetimeIndex(group["date"])
        h_scale = group["horizon"].to_numpy(dtype=float) / SLOPE_LOOKBACK

        components: dict[int, pd.Series] = {}
        for period in (*CLOUD_PERIODS, REFERENCE_PERIOD):
            line = kama(prices, er_window=period)
            components[period] = np.log(line / line.shift(SLOPE_LOOKBACK))

        slopes = pd.DataFrame({
            period: series.reindex(dates).to_numpy(dtype=float)
            for period, series in components.items()
        }, index=group.index)

        # Each component is scored individually; no component is hidden inside
        # a single fast/slow proxy. Raw and 50%-shrunk forecasts are both tested.
        for period in CLOUD_PERIODS:
            values = slopes[period].to_numpy(dtype=float)
            for shrink in (1.0, 0.5):
                item = group.copy()
                item["model"] = f"kama_cloud_component_{period}" + ("" if shrink == 1.0 else "_shrink50")
                item["prediction"] = values * h_scale * shrink
                frames.append(item)

        component_slopes = slopes[list(CLOUD_PERIODS)]
        valid_count = component_slopes.notna().sum(axis=1)
        breadth = np.sign(component_slopes).mean(axis=1, skipna=True)
        median_slope = component_slopes.median(axis=1)
        fast_reference_gap = (
            np.log(kama(prices, er_window=5) / kama(prices, er_window=REFERENCE_PERIOD))
            .reindex(dates).to_numpy(dtype=float)
        )

        for model, signal in (
            ("kama_cloud_breadth", breadth),
            ("kama_cloud_median_slope", median_slope),
            ("kama_cloud_fast_reference_gap", pd.Series(fast_reference_gap, index=group.index)),
        ):
            values = np.asarray(signal, dtype=float)
            for shrink in (1.0, 0.5):
                item = group.copy()
                item["model"] = model + ("" if shrink == 1.0 else "_shrink50")
                item["prediction"] = values * h_scale * shrink
                frames.append(item)

        # Directional regime: fraction of component KAMAs rising/falling.
        # Neutral unless at least 60% of valid components agree.
        valid = valid_count >= 15
        state = np.where(valid & (breadth >= 0.60), 1,
                         np.where(valid & (breadth <= -0.60), -1, 0))
        regime = group[["ticker", "date", "horizon", "actual"]].copy()
        regime["state"] = state
        # Keep the original public model label expected by the regression test
        # while retaining the concise alias used by newer reports.
        for model_name in ("kama_cloud_19_breadth_regime", "kama_cloud_regime"):
            frames.append(regime.assign(model=model_name,
                                        prediction=state.astype(float) * 1e-6))

    return pd.concat(frames, ignore_index=True) if frames else pd.DataFrame()


def main() -> None:
    root = Path(__file__).resolve().parents[2]
    reports, prices = root / "reports", root / "data/prices"
    walkforward = pd.read_csv(reports / "walkforward_predictions.csv")
    candidates = build_cloud_component_candidates(walkforward, prices)
    metrics = candidate_metrics(candidates)
    metrics.to_csv(reports / "kama_cloud_component_metrics_by_etf.csv", index=False)
    summary = metrics.groupby(["model", "horizon"]).agg(
        etfs=("ticker", "nunique"), observations=("n", "sum"),
        mean_etf_mae=("mae", "mean"), mean_etf_zero_mae=("zero_mae", "mean"),
        mean_etf_skill=("skill_vs_zero", "mean"),
        mean_etf_balanced_accuracy=("balanced_accuracy", "mean"),
        mean_etf_correlation=("correlation", "mean"),
    ).reset_index()
    summary.to_csv(reports / "kama_cloud_component_summary.csv", index=False)
    regime_direction_summary(candidates).to_csv(
        reports / "kama_cloud_19_regime_summary.csv", index=False
    )
    print(summary.to_string(index=False))


if __name__ == "__main__":
    main()
