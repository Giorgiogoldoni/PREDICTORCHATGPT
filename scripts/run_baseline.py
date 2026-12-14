from __future__ import annotations

import argparse
import time
from pathlib import Path

import numpy as np
import pandas as pd
import yfinance as yf

from predictorchatgpt.engine import evaluate_forecasts, forecast_frame

ROOT = Path(__file__).resolve().parents[1]
REGISTRY, DATA, REPORTS = ROOT / "data/universe_registry.csv", ROOT / "data/prices", ROOT / "reports"


def yahoo_symbol(row):
    ticker, venue = str(row.get("ticker", "")).strip(), str(row.get("listing_venue", "")).lower()
    if not ticker or ticker.lower() == "nan":
        return None
    if "." in ticker:
        return ticker
    if "borsa italiana" in venue or "euronext milan" in venue:
        return ticker + ".MI"
    if "xetra" in venue:
        return ticker + ".DE"
    return None


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--period", default="max")
    parser.add_argument("--pause", type=float, default=0.25)
    args = parser.parse_args()
    registry = pd.read_csv(REGISTRY).fillna("")
    DATA.mkdir(parents=True, exist_ok=True)
    REPORTS.mkdir(parents=True, exist_ok=True)
    coverage, details, metrics, quality = [], [], [], []
    for _, row in registry.iterrows():
        symbol = yahoo_symbol(row)
        rec = {"ticker_registry": row["ticker"], "yahoo_symbol": symbol or "", "isin": row["isin"], "category": row["category"], "status": "unresolved", "bars": 0, "first_date": "", "last_date": ""}
        if symbol:
            try:
                raw = yf.download(symbol, period=args.period, interval="1d", auto_adjust=True, progress=False, threads=False)
                if raw.empty:
                    rec["status"] = "no_data"
                else:
                    close = raw["Close"]
                    if isinstance(close, pd.DataFrame):
                        close = close.iloc[:, 0]
                    close = close.dropna().astype(float)
                    close = close[np.isfinite(close) & (close > 0)]
                    close = close[~close.index.duplicated(keep="last")].sort_index()
                    returns = close.pct_change()
                    for dt, ret in returns[returns.abs() >= 0.50].items():
                        quality.append({"ticker": symbol, "date": str(dt.date()), "daily_return": float(ret), "flag": "absolute_daily_return_ge_50pct", "action": "REVIEW_PROVIDER_OR_CORPORATE_ACTION; NOT_AUTO_CORRECTED"})
                    rec.update(status="downloaded", bars=len(close), first_date=str(close.index.min().date()), last_date=str(close.index.max().date()))
                    raw.to_csv(DATA / f"{symbol.replace('.', '_')}.csv")
                    if len(close) >= 253:
                        fc = forecast_frame(close)
                        detail, metric = evaluate_forecasts(close, fc, symbol)
                        if not detail.empty:
                            details.append(detail.assign(category=row["category"], isin=row["isin"]))
                            metrics.append(metric.assign(category=row["category"], isin=row["isin"]))
                    else:
                        rec["status"] = "insufficient_history"
            except Exception as exc:
                rec["status"], rec["error"] = "error", str(exc)[:300]
        coverage.append(rec)
        time.sleep(args.pause)
    # Always write every expected report, even when the data provider returns no usable rows.
    pd.DataFrame(coverage).to_csv(REPORTS / "data_coverage.csv", index=False)
    detail_cols = ["ticker", "date", "horizon", "model", "prediction", "actual", "category", "isin"]
    metric_cols = ["ticker", "horizon", "model", "n", "mae", "rmse", "mae_zero_baseline", "mae_skill_vs_zero", "directional_accuracy", "balanced_accuracy", "directional_coverage", "correlation", "category", "isin"]
    pd.concat(details, ignore_index=True).reindex(columns=detail_cols).to_csv(REPORTS / "walkforward_predictions.csv", index=False) if details else pd.DataFrame(columns=detail_cols).to_csv(REPORTS / "walkforward_predictions.csv", index=False)
    pd.concat(metrics, ignore_index=True).reindex(columns=metric_cols).to_csv(REPORTS / "baseline_metrics_by_etf.csv", index=False) if metrics else pd.DataFrame(columns=metric_cols).to_csv(REPORTS / "baseline_metrics_by_etf.csv", index=False)
    pd.DataFrame(quality, columns=["ticker", "date", "daily_return", "flag", "action"]).to_csv(REPORTS / "price_quality_flags.csv", index=False)
    print(f"ETF censiti: {len(registry)} | scaricati: {sum(x['status']=='downloaded' for x in coverage)} | storico insufficiente: {sum(x['status']=='insufficient_history' for x in coverage)} | anomalie da revisionare: {len(quality)}")


if __name__ == "__main__":
    main()
