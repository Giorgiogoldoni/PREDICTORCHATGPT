from __future__ import annotations

import argparse
from pathlib import Path

import numpy as np
import pandas as pd

from predictorchatgpt.engine import kama


def build_kama_candidates(walkforward: pd.DataFrame, prices_dir: Path) -> pd.DataFrame:
    """Build causal KAMA5/KAMA-cloud candidate forecasts on baseline origins."""
    base = walkforward[["ticker", "date", "horizon", "actual", "category", "isin"]].drop_duplicates(
        ["ticker", "date", "horizon"]
    ).copy()
    base["date"] = pd.to_datetime(base["date"])
    frames = []
    for ticker, group in base.groupby("ticker"):
        path = prices_dir / f"{str(ticker).replace('.', '_')}.csv"
        if not path.exists():
            continue
        prices = pd.read_csv(path, parse_dates=["Date"]).set_index("Date")["Close"].astype(float)
        prices = prices.sort_index()
        prices = prices[~prices.index.duplicated(keep="last")]
        prices = prices[np.isfinite(prices) & (prices > 0)]
        fast = kama(prices, er_window=5)
        slow = kama(prices, er_window=10)
        slope5 = np.log(fast / fast.shift(5))
        cloud_gap = np.log(fast / slow)
        g = group.copy()
        h_scale = g["horizon"].to_numpy(dtype=float) / 5.0
        for model, signal in (("kama5_slope", slope5), ("kama_cloud_gap", cloud_gap)):
            values = signal.reindex(pd.DatetimeIndex(g["date"])).to_numpy(dtype=float)
            for shrink in (1.0, 0.5):
                name = model if shrink == 1.0 else f"{model}_shrink50"
                item = g.copy()
                item["model"] = name
                item["prediction"] = values * h_scale * shrink
                frames.append(item)
        spread = cloud_gap.reindex(pd.DatetimeIndex(g["date"])).to_numpy(dtype=float)
        slope = slope5.reindex(pd.DatetimeIndex(g["date"])).to_numpy(dtype=float)
        state = np.where((spread > 0) & (slope > 0), 1,
                         np.where((spread < 0) & (slope < 0), -1, 0))
        regime = g[["ticker", "date", "horizon", "actual"]].copy()
        regime["state"] = state
        frames.append(regime.assign(model="kama_cloud_regime", prediction=state.astype(float) * 1e-6))
    return pd.concat(frames, ignore_index=True) if frames else pd.DataFrame()


def balanced_accuracy(actual: pd.Series, predicted: pd.Series) -> float:
    actual_sign = np.sign(actual.to_numpy(dtype=float))
    pred_sign = np.sign(predicted.to_numpy(dtype=float))
    pos, neg = actual_sign > 0, actual_sign < 0
    if not pos.any() or not neg.any():
        return np.nan
    return float(((pred_sign[pos] > 0).mean() + (pred_sign[neg] < 0).mean()) / 2)


def candidate_metrics(candidates: pd.DataFrame) -> pd.DataFrame:
    rows = []
    for (ticker, horizon, model), group in candidates.groupby(["ticker", "horizon", "model"]):
        if model == "kama_cloud_regime":
            continue
        error = (group["prediction"] - group["actual"]).abs()
        zero = group["actual"].abs()
        rows.append({
            "ticker": ticker, "horizon": horizon, "model": model, "n": len(group),
            "mae": float(error.mean()), "zero_mae": float(zero.mean()),
            "skill_vs_zero": float(1 - error.mean() / zero.mean()) if zero.mean() > 0 else np.nan,
            "balanced_accuracy": balanced_accuracy(group["actual"], group["prediction"]),
            "correlation": float(group["prediction"].corr(group["actual"])),
        })
    return pd.DataFrame(rows)


def hac_mean(values: pd.Series, lag: int) -> tuple[int, float, float, float]:
    x = values.dropna().to_numpy(dtype=float)
    n = len(x)
    if n < 3:
        return n, np.nan, np.nan, np.nan
    centered = x - x.mean()
    variance = float(np.dot(centered, centered) / n)
    for k in range(1, min(lag, n - 1) + 1):
        gamma = float(np.dot(centered[k:], centered[:-k]) / n)
        variance += 2 * (1 - k / (lag + 1)) * gamma
    se = float(np.sqrt(max(variance, 0) / n))
    t_stat = float((x.mean() - 0.5) / se) if se > 0 else np.nan
    return n, float(x.mean()), se, t_stat


def regime_direction_summary(candidates: pd.DataFrame) -> pd.DataFrame:
    regime = candidates[candidates["model"] == "kama_cloud_regime"].copy()
    if regime.empty:
        return pd.DataFrame()
    regime["state"] = np.sign(regime["prediction"]).astype(int)
    regime["actual_sign"] = np.sign(regime["actual"])
    all_dates = pd.Series(pd.to_datetime(regime["date"]).drop_duplicates().sort_values().to_numpy())
    cut = all_dates.iloc[int(len(all_dates) * 0.8)] if len(all_dates) >= 5 else all_dates.iloc[-1]
    rows = []
    for period, subset in (("full", regime), ("last20pct", regime[regime["date"] >= cut])):
        for horizon, group in subset[subset["state"] != 0].groupby("horizon"):
            daily = []
            for date, cross_section in group.groupby("date"):
                pos = cross_section["actual_sign"] > 0
                neg = cross_section["actual_sign"] < 0
                if pos.any() and neg.any():
                    score = ((cross_section.loc[pos, "state"] > 0).mean()
                             + (cross_section.loc[neg, "state"] < 0).mean()) / 2
                    daily.append((date, float(score)))
            series = pd.Series([value for _, value in daily])
            n, mean, se, t_stat = hac_mean(series, int(horizon) - 1)
            rows.append({
                "period": period, "horizon": horizon, "n_dates": n,
                "balanced_accuracy_by_date": mean, "hac_se": se,
                "hac_t_vs_50pct": t_stat,
                "coverage": float((group["state"] != 0).mean()),
            })
    return pd.DataFrame(rows)


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--reports-dir", type=Path, default=Path("reports"))
    parser.add_argument("--prices-dir", type=Path, default=Path("data/prices"))
    args = parser.parse_args()
    walkforward = pd.read_csv(args.reports_dir / "walkforward_predictions.csv")
    candidates = build_kama_candidates(walkforward, args.prices_dir)
    metrics = candidate_metrics(candidates)
    metrics.to_csv(args.reports_dir / "kama_candidate_metrics_by_etf.csv", index=False)
    summary = metrics.groupby(["model", "horizon"]).agg(
        etfs=("ticker", "nunique"), observations=("n", "sum"),
        mean_etf_mae=("mae", "mean"), mean_etf_zero_mae=("zero_mae", "mean"),
        mean_etf_skill=("skill_vs_zero", "mean"),
        mean_etf_balanced_accuracy=("balanced_accuracy", "mean"),
        mean_etf_correlation=("correlation", "mean"),
    ).reset_index()
    summary.to_csv(args.reports_dir / "kama_candidate_screen_summary.csv", index=False)
    regime_direction_summary(candidates).to_csv(args.reports_dir / "kama_regime_direction_summary.csv", index=False)
    print(summary.to_string(index=False))


if __name__ == "__main__":
    main()
