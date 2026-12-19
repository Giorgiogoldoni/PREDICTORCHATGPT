from __future__ import annotations

import argparse
import hashlib
import os
import time
from pathlib import Path

import numpy as np
import pandas as pd
import yfinance as yf

from predictorchatgpt.engine import audit_price_series, classify_data_quality, evaluate_forecasts, forecast_frame, resolve_yahoo_symbol
from predictorchatgpt.ledger import append_forecast_ledger
from predictorchatgpt.evaluation import mature_forecasts, prospective_metrics, prospective_hac_inference

ROOT = Path(__file__).resolve().parents[1]
REGISTRY, DATA, REPORTS = ROOT / "data/universe_registry.csv", ROOT / "data/prices", ROOT / "reports"
LEDGER = ROOT / "archive/forecast_ledger.csv"
MODEL_VERSION = hashlib.sha256((ROOT / "src/predictorchatgpt/engine.py").read_bytes()).hexdigest()


def yahoo_symbol(row):
    return resolve_yahoo_symbol(row.get("ticker", ""), row.get("listing_venue", ""))


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--period", default="max")
    parser.add_argument("--pause", type=float, default=0.25)
    args = parser.parse_args()
    registry = pd.read_csv(REGISTRY).fillna("")
    DATA.mkdir(parents=True, exist_ok=True)
    REPORTS.mkdir(parents=True, exist_ok=True)
    coverage, details, metrics, quality, latest_snapshots = [], [], [], [], []
    for _, row in registry.iterrows():
        symbol = yahoo_symbol(row)
        rec = {"ticker_registry": row["ticker"], "yahoo_symbol": symbol or "", "isin": row["isin"], "category": row["category"], "status": "unresolved", "quality_status": "not_checked", "quality_flags": 0, "bars": 0, "first_date": "", "last_date": ""}
        if symbol:
            try:
                raw = yf.download(symbol, period=args.period, interval="1d", auto_adjust=True, progress=False, threads=False)
                if raw.empty:
                    rec["status"] = "no_data"
                else:
                    # yfinance auto_adjust=True supplies split/dividend-adjusted OHLC.
                    # Flatten single-symbol MultiIndex columns before persisting so
                    # downstream readers can consume Open/High/Low/Close consistently.
                    adjusted = pd.DataFrame(index=raw.index)
                    available_fields = set(raw.columns.get_level_values(0)) if isinstance(raw.columns, pd.MultiIndex) else set(raw.columns)
                    for field in ("Open", "High", "Low", "Close", "Volume"):
                        if field not in available_fields:
                            continue
                        values = raw[field]
                        if isinstance(values, pd.DataFrame):
                            values = values.iloc[:, 0]
                        adjusted[field] = pd.to_numeric(values, errors="coerce")
                    if "Close" not in adjusted:
                        rec["status"] = "missing_close"
                        coverage.append(rec)
                        continue
                    adjusted = adjusted.dropna(subset=["Close"])
                    adjusted = adjusted[~adjusted.index.duplicated(keep="last")].sort_index()
                    close = adjusted["Close"].dropna().astype(float)
                    close = close[np.isfinite(close) & (close > 0)]
                    adjusted = adjusted.loc[close.index]
                    flags = audit_price_series(close)
                    for flag in flags:
                        quality.append({"ticker": symbol, **flag})
                    status, quality_status, eligible = classify_data_quality(flags, len(close))
                    rec.update(status=status, quality_status=quality_status, quality_flags=len(flags), bars=len(close), first_date=str(close.index.min().date()), last_date=str(close.index.max().date()))
                    # Preserve the full adjusted OHLCV history; downstream Heikin-Ashi
                    # calculations require Open/High/Low as well as Close.
                    adjusted.to_csv(DATA / f"{symbol.replace('.', '_')}.csv")
                    # Price jumps and single gaps >90 days block the series; ordinary gaps do not.
                    if eligible:
                        fc = forecast_frame(close)
                        if not fc.empty:
                            latest = fc.iloc[-1]
                            origin = pd.Timestamp(latest["date"]).date().isoformat()
                            for h in (5, 10, 20):
                                suffix = f"_{h}d"
                                for column in [c for c in fc.columns if c.endswith(suffix)]:
                                    latest_snapshots.append({
                                        "ticker": symbol, "isin": row["isin"], "category": row["category"],
                                        "origin_date": origin, "close": float(latest["close"]),
                                        "horizon": h, "model": column[:-len(suffix)], "prediction": latest[column],
                                    })
                        detail, metric = evaluate_forecasts(close, fc, symbol)
                        if not detail.empty:
                            details.append(detail.assign(category=row["category"], isin=row["isin"]))
                            metrics.append(metric.assign(category=row["category"], isin=row["isin"]))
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
    pd.DataFrame(quality, columns=["ticker", "date", "daily_return", "gap_days", "flag", "action"]).to_csv(REPORTS / "price_quality_flags.csv", index=False)
    appended = append_forecast_ledger(
        LEDGER, latest_snapshots, source_sha=os.getenv("GITHUB_SHA", "local"),
        model_version=MODEL_VERSION, run_id=os.getenv("GITHUB_RUN_ID", "local"), captured_at_utc=pd.Timestamp.now(tz="UTC").isoformat(),
    )
    evaluation_count, evaluations = mature_forecasts(
        LEDGER, DATA, ROOT / "archive/forecast_evaluations.csv",
        source_sha=os.getenv("GITHUB_SHA", "local"),
        run_id=os.getenv("GITHUB_RUN_ID", "local"),
        evaluated_at_utc=pd.Timestamp.now(tz="UTC").isoformat(),
    )
    prospective_metrics(evaluations).to_csv(REPORTS / "prospective_oos_metrics.csv", index=False)
    prospective_hac_inference(evaluations).to_csv(REPORTS / "prospective_hac_inference.csv", index=False)
    print(f"Previsioni prospettiche archiviate: {appended} | valutazioni maturate: {evaluation_count}")
    print(f"Valutazioni prospettiche totali: {len(evaluations)} | archivio: {ROOT / 'archive/forecast_evaluations.csv'}")
    print(f"ETF censiti: {len(registry)} | scaricati: {sum(x['status'] in ('downloaded', 'downloaded_with_gaps', 'data_quality_review', 'insufficient_history') for x in coverage)} | gap warning: {sum(x['status']=='downloaded_with_gaps' for x in coverage)} | in revisione qualità: {sum(x['status']=='data_quality_review' for x in coverage)} | storico insufficiente: {sum(x['status']=='insufficient_history' for x in coverage)} | flag qualità: {len(quality)}")


if __name__ == "__main__":
    main()
