from __future__ import annotations

import argparse
from pathlib import Path

import numpy as np
import pandas as pd

from predictorchatgpt.candles import clean_positive_ohlc, heikin_ashi, tillson_t3
from predictorchatgpt.engine import kama

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "data/prices"
REPORTS = ROOT / "reports"


def signal_states(frame: pd.DataFrame) -> tuple[pd.DataFrame, np.ndarray, np.ndarray]:
    x = clean_positive_ohlc(frame)
    close = x["Close"]
    fast, slow = kama(close, er_window=5), kama(close, er_window=10)
    k_bull = (fast > slow) & (fast > fast.shift(5))
    k_bear = (fast < slow) & (fast < fast.shift(5))
    k_state = np.select([k_bull, k_bear], [1, -1], default=0).astype(int)

    ha = heikin_ashi(x)
    line = tillson_t3(ha["close"], length=5, volume_factor=0.7)
    h_bull = (ha["close"] > line) & (line > line.shift(5))
    h_bear = (ha["close"] < line) & (line < line.shift(5))
    h_state = np.select([h_bull, h_bear], [1, -1], default=0).astype(int)
    return x, k_state, h_state


def evaluate_universe(coverage: pd.DataFrame) -> pd.DataFrame:
    eligible = coverage[
        coverage["status"].isin(["downloaded", "downloaded_with_gaps"])
        & (pd.to_numeric(coverage["bars"], errors="coerce") >= 252)
    ]
    rows = []
    for item in eligible.to_dict("records"):
        ticker = str(item["yahoo_symbol"])
        path = DATA / (ticker.replace(".", "_") + ".csv")
        if not path.exists():
            continue
        frame = pd.read_csv(path, index_col=0, parse_dates=True).sort_index()
        frame = frame[~frame.index.duplicated(keep="last")]
        x, kama_state, ha_state = signal_states(frame)
        dates = pd.DatetimeIndex(x.index)
        close = x["Close"].to_numpy(dtype=float)
        day_gaps = np.diff(dates.values).astype("timedelta64[D]").astype(int)
        daily_returns = np.diff(close) / close[:-1]
        bad_gap = np.r_[0, (day_gaps > 7).astype(int)]
        bad_return = np.r_[0, (np.abs(daily_returns) >= 0.50).astype(int)]
        gap_cum = np.r_[0, np.cumsum(bad_gap)]
        return_cum = np.r_[0, np.cumsum(bad_return)]

        for horizon in (10, 20):
            for origin in range(len(close) - horizon):
                target = origin + horizon
                if gap_cum[target] != gap_cum[origin] or return_cum[target] != return_cum[origin]:
                    continue
                actual = int(np.sign(np.log(close[target] / close[origin])))
                if actual == 0:
                    continue
                k_state = int(kama_state[origin])
                h_state = int(ha_state[origin])
                rows.append({
                    "ticker": ticker,
                    "origin_date": dates[origin].date().isoformat(),
                    "horizon": horizon,
                    "actual": actual,
                    "kama": k_state,
                    "ha_t3": h_state,
                    "combo_agreement": k_state if k_state == h_state else 0,
                    "kama_contrarian": -k_state,
                    "ha_t3_contrarian": -h_state,
                    "combo_contrarian": -(k_state if k_state == h_state else 0),
                })
    return pd.DataFrame(rows)


def summarize(frame: pd.DataFrame, sample: str) -> pd.DataFrame:
    records = []
    for horizon, group in frame.groupby("horizon"):
        for model, column in (
            ("KAMA", "kama"),
            ("HA_T3", "ha_t3"),
            ("COMBO_AGREEMENT", "combo_agreement"),
            ("KAMA_CONTRARIAN", "kama_contrarian"),
            ("HA_T3_CONTRARIAN", "ha_t3_contrarian"),
            ("COMBO_CONTRARIAN", "combo_contrarian"),
        ):
            active = group[column] != 0
            actual = group["actual"]
            prediction = group[column]
            up = actual == 1
            down = actual == -1
            sensitivity_all = float((prediction[up] == 1).mean()) if up.any() else np.nan
            specificity_all = float((prediction[down] == -1).mean()) if down.any() else np.nan
            active_group = group.loc[active]
            active_actual = active_group["actual"]
            active_prediction = active_group[column]
            active_up = active_actual == 1
            active_down = active_actual == -1
            sensitivity_active = float((active_prediction[active_up] == 1).mean()) if active_up.any() else np.nan
            specificity_active = float((active_prediction[active_down] == -1).mean()) if active_down.any() else np.nan
            records.append({
                "sample": sample,
                "horizon": int(horizon),
                "model": model,
                "n_origins": len(group),
                "n_tickers": int(group["ticker"].nunique()),
                "coverage": float(active.mean()),
                "directional_accuracy_active": float((active_prediction == active_actual).mean()) if len(active_group) else np.nan,
                "balanced_accuracy_active": (sensitivity_active + specificity_active) / 2
                    if np.isfinite(sensitivity_active) and np.isfinite(specificity_active) else np.nan,
                "balanced_accuracy_all": (sensitivity_all + specificity_all) / 2
                    if np.isfinite(sensitivity_all) and np.isfinite(specificity_all) else np.nan,
                "bull_precision": float((actual[prediction == 1] == 1).mean()) if (prediction == 1).any() else np.nan,
                "bear_precision": float((actual[prediction == -1] == -1).mean()) if (prediction == -1).any() else np.nan,
                "actual_up_share": float(up.mean()),
            })
    return pd.DataFrame(records)


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--coverage", default=str(REPORTS / "data_coverage.csv"))
    args = parser.parse_args()
    coverage = pd.read_csv(args.coverage)
    evaluations = evaluate_universe(coverage)
    if evaluations.empty:
        raise SystemExit("No eligible ETF observations found.")
    recent = evaluations.sort_values(["ticker", "horizon", "origin_date"]).copy()
    recent["rank"] = recent.groupby(["ticker", "horizon"]).cumcount()
    recent["count"] = recent.groupby(["ticker", "horizon"])["rank"].transform("size")
    recent = recent[recent["rank"] >= np.floor(recent["count"] * 0.80)]
    summary = pd.concat([
        summarize(evaluations, "full_sample"),
        summarize(recent, "latest_20pct_per_ticker"),
    ], ignore_index=True)
    REPORTS.mkdir(parents=True, exist_ok=True)
    summary.to_csv(REPORTS / "regime_combination_screen.csv", index=False)
    print(summary.to_string(index=False))


if __name__ == "__main__":
    main()
