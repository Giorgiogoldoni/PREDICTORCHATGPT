from __future__ import annotations

"""Isolated KAMA Cloud exit-policy audit. Does not alter production signals."""

from pathlib import Path
import numpy as np
import pandas as pd

from predictorchatgpt.engine import kama
from predictorchatgpt.data_quality import eligible_price_paths

PERIODS = tuple(range(5, 100, 5))
MIN_BARS = 260
EXIT_VARIANTS = ("A_sell_50pp", "B_sell_25pp_twice", "C_red_only", "D_slope_accel_confirm", "E_current_production")


def build_signals(frame: pd.DataFrame) -> pd.DataFrame:
    required = {"Open", "High", "Low", "Close"}
    if not required.issubset(frame.columns):
        raise ValueError(f"OHLC columns required: {sorted(required)}")
    x = frame.copy()
    x.index = pd.to_datetime(x.index)
    x = x.sort_index()
    x = x[~x.index.duplicated(keep="last")]
    for col in required:
        x[col] = pd.to_numeric(x[col], errors="coerce")
    x = x.dropna(subset=list(required))
    x = x[(x[list(required)] > 0).all(axis=1)]
    close = x.Close.astype(float)
    if len(close) < MIN_BARS:
        return pd.DataFrame(index=x.index)

    cloud = pd.DataFrame({p: kama(close, er_window=p) for p in PERIODS})
    log_cloud = np.log(cloud)
    width = log_cloud.max(axis=1) - log_cloud.min(axis=1)
    component_slopes = log_cloud.diff(5)
    valid = component_slopes.notna().sum(axis=1) >= 15
    breadth = np.sign(component_slopes).mean(axis=1)
    colour = pd.Series(0, index=x.index, dtype=int)
    colour.loc[valid & (breadth >= .60)] = 1
    colour.loc[valid & (breadth <= -.60)] = -1
    center = log_cloud.mean(axis=1)
    slope5 = (center - center.shift(5)) / 5.0
    accel5 = (slope5 - slope5.shift(5)) / 5.0
    return pd.DataFrame({
        "open": x.Open, "close": close, "width": width, "colour": colour,
        "first_narrow": ((width.shift(1) > width.shift(2)) &
                         (width < width.shift(1))).fillna(False),
        "narrowing": (width < width.shift(1)).fillna(False),
        "green_transition": ((colour == 1) & (colour.shift(1) != 1)).fillna(False),
        "red_transition": ((colour == -1) & (colour.shift(1) != -1)).fillna(False),
        "slope_center_5": slope5, "accel_center_5": accel5,
    })


def simulate(signals: pd.DataFrame, ticker: str, variant: str) -> tuple[dict, pd.DataFrame]:
    if variant not in EXIT_VARIANTS:
        raise ValueError(f"Unknown exit variant: {variant}")
    if signals.empty or len(signals) < 3:
        return {}, pd.DataFrame()

    position = 0.0
    red_phase_active = False
    red_tranches = 0
    green_contractions_sold = 0
    nav = 1.0
    episode_start_nav = None
    episode_returns = []
    events, daily = [], []
    dates = list(signals.index)

    # Close t decision, next-session open fill. Last bar is not a decision bar.
    for i in range(2, len(signals) - 1):
        row = signals.iloc[i]
        old = position
        target = position
        reason = None
        colour = int(row.colour)

        # Entry engine deliberately matches KAMA CLOUD ELASTIC 2.0.
        if bool(row.green_transition):
            red_phase_active = False
            red_tranches = 2
            green_contractions_sold = 0
            target, reason = min(1.0, position + .50), "entry_green_add_50"
        elif bool(row.red_transition):
            red_phase_active = False
            red_tranches = 0
            green_contractions_sold = 0
            if position > 0:
                target, reason = 0.0, "red_confirmation_exit"
        else:
            if colour == -1 and bool(row.first_narrow) and position < .50:
                red_phase_active = True
            if red_phase_active and colour == -1 and bool(row.narrowing) and red_tranches < 2:
                red_tranches += 1
                target = min(.50, red_tranches * .25)
                reason = f"red_entry_tranche_{red_tranches}"
                if red_tranches >= 2:
                    red_phase_active = False

            # Exit rules are the only dimension changed between variants.
            if colour == 1 and bool(row.first_narrow) and position > 0:
                if variant == "A_sell_50pp" and green_contractions_sold < 1:
                    target = max(0.0, position - .50)
                    reason = "green_contraction_sell_50pp"
                    green_contractions_sold += 1
                elif variant == "B_sell_25pp_twice" and green_contractions_sold < 2:
                    target = max(0.0, position - .25)
                    reason = "green_contraction_sell_25pp"
                    green_contractions_sold += 1
                elif (variant == "E_current_production" and green_contractions_sold < 1 and position >= 1.0):
                    target = max(0.0, position - .50)
                    reason = "production_green_contraction_sell_50pp_at_full_position"
                    green_contractions_sold += 1
                elif (variant == "D_slope_accel_confirm" and green_contractions_sold < 1
                      and pd.notna(row.slope_center_5) and pd.notna(row.accel_center_5)
                      and row.slope_center_5 <= 0 and row.accel_center_5 < 0):
                    target = max(0.0, position - .50)
                    reason = "green_contraction_slope_accel_confirmed"
                    green_contractions_sold += 1

        fill = signals.iloc[i + 1]
        fill_price = float(fill.open)
        if reason and target != old:
            if old == 0 and target > 0:
                episode_start_nav = nav
            events.append({
                "ticker": ticker, "variant": variant, "signal_date": dates[i],
                "execution_date": dates[i + 1], "reason": reason,
                "old_position": old, "new_position": target, "execution_open": fill_price,
                "slope_center_5": row.slope_center_5, "accel_center_5": row.accel_center_5,
            })
            position = target

        overnight = old * (fill_price / float(row.close) - 1.0)
        intraday = position * (float(fill.close) / fill_price - 1.0)
        period_return = overnight + intraday
        nav *= 1.0 + period_return
        daily.append({
            "ticker": ticker, "variant": variant, "date": dates[i + 1],
            "position": position, "return": period_return, "equity": nav,
        })
        if old > 0 and position == 0 and episode_start_nav is not None:
            episode_returns.append(nav / episode_start_nav - 1.0)
            episode_start_nav = None

    if not daily:
        return {}, pd.DataFrame(events)
    d = pd.DataFrame(daily)
    r = d["return"]
    equity = d["equity"]
    years = max((pd.Timestamp(d.date.iloc[-1]) - pd.Timestamp(d.date.iloc[0])).days, 1) / 365.25
    final = float(equity.iloc[-1])
    drawdown = equity / np.maximum.accumulate(np.r_[1.0, equity])[1:] - 1.0
    completed = np.asarray(episode_returns, dtype=float)
    stats = {
        "ticker": ticker, "variant": variant, "sample_start": str(d.date.iloc[0].date()),
        "sample_end": str(d.date.iloc[-1].date()), "observations": len(d),
        "total_return": final - 1.0,
        "cagr": final ** (1.0 / years) - 1.0 if final > 0 else np.nan,
        "max_drawdown": float(drawdown.min()), "exposure": float(d.position.mean()),
        "transactions": len(events), "completed_trades": int(len(completed)),
        "losing_trades": int((completed < 0).sum()),
        "winning_trades": int((completed > 0).sum()),
        "win_rate": float((completed > 0).mean()) if len(completed) else np.nan,
        "mean_trade_return": float(completed.mean()) if len(completed) else np.nan,
    }
    return stats, pd.DataFrame(events)


def buy_and_hold(frame: pd.DataFrame, ticker: str, variant: str) -> dict:
    x = frame.copy()
    x.index = pd.to_datetime(x.index)
    x = x.sort_index()
    x = x[~x.index.duplicated(keep="last")]
    x = x.dropna(subset=["Open", "Close"])
    if len(x) < 3:
        return {}
    # Identical close-to-next-close measurement window as the strategy.
    daily = x.iloc[2:-1]
    nxt = x.iloc[3:]
    returns = (nxt.Close.to_numpy(dtype=float) / daily.Close.to_numpy(dtype=float)) - 1.0
    equity = np.cumprod(1.0 + returns)
    years = max((daily.index[-1] - daily.index[0]).days, 1) / 365.25
    dd = equity / np.maximum.accumulate(np.r_[1.0, equity])[1:] - 1.0
    final = float(equity[-1])
    return {
        "ticker": ticker, "variant": variant, "sample_start": str(nxt.index[0].date()),
        "sample_end": str(nxt.index[-1].date()), "observations": len(returns),
        "total_return": final - 1.0,
        "cagr": final ** (1.0 / years) - 1.0 if final > 0 else np.nan,
        "max_drawdown": float(dd.min()), "exposure": 1.0, "transactions": 1,
        "completed_trades": 1, "losing_trades": int(final < 1.0),
        "winning_trades": int(final > 1.0), "win_rate": float(final > 1.0),
        "mean_trade_return": final - 1.0,
    }


def run_sample(frame: pd.DataFrame, ticker: str, sample: str) -> tuple[list[dict], list[dict], list[pd.DataFrame]]:
    signals = build_signals(frame)
    if signals.empty:
        return [], [], []
    frame = frame.reindex(signals.index).copy()
    if sample == "holdout_30pct":
        split = int(len(signals) * .70)
        signals = signals.iloc[split:].copy()
        frame = frame.loc[signals.index].copy()
    strategy_rows, bh_rows, event_rows = [], [], []
    for variant in EXIT_VARIANTS:
        stats, events = simulate(signals, ticker, variant)
        if stats:
            stats["sample"] = sample
            strategy_rows.append(stats)
            if not events.empty:
                event_rows.append(events.assign(sample=sample))
        bh = buy_and_hold(frame, ticker, "BUY_AND_HOLD")
        if bh:
            bh["sample"] = sample
            bh_rows.append(bh)
    return strategy_rows, bh_rows[:1], event_rows


def main() -> None:
    root = Path(__file__).resolve().parents[1]
    reports, prices = root / "reports", root / "data/prices"
    reports.mkdir(exist_ok=True)
    paths = eligible_price_paths(prices, reports / "data_coverage.csv")
    strategies, benchmarks, ledgers = [], [], []
    for path in paths:
        ticker = path.stem.replace("_", ".")
        frame = pd.read_csv(path, index_col=0, parse_dates=True)
        if not {"Open", "High", "Low", "Close"}.issubset(frame.columns):
            continue
        for sample in ("full_history", "holdout_30pct"):
            s, b, e = run_sample(frame, ticker, sample)
            strategies.extend(s)
            benchmarks.extend(b)
            ledgers.extend(e)
    if not strategies:
        raise RuntimeError("Exit audit found no eligible ETF histories")
    strategy_df = pd.DataFrame(strategies)
    benchmark_df = pd.DataFrame(benchmarks)
    events_df = pd.concat(ledgers, ignore_index=True) if ledgers else pd.DataFrame()
    strategy_df.to_csv(reports / "kama_cloud_exit_audit_by_etf.csv", index=False)
    benchmark_df.to_csv(reports / "kama_cloud_exit_audit_buy_hold.csv", index=False)
    events_df.to_csv(reports / "kama_cloud_exit_audit_events.csv", index=False)
    summary = (strategy_df.groupby(["sample", "variant"], as_index=False)
               .agg(etfs=("ticker", "nunique"), mean_cagr=("cagr", "mean"),
                    median_cagr=("cagr", "median"), mean_total_return=("total_return", "mean"),
                    mean_max_drawdown=("max_drawdown", "mean"), mean_exposure=("exposure", "mean"),
                    mean_transactions=("transactions", "mean"),
                    completed_trades=("completed_trades", "sum"),
                    winning_trades=("winning_trades", "sum"),
                    losing_trades=("losing_trades", "sum"),
                    mean_win_rate=("win_rate", "mean")))
    summary["pooled_win_rate"] = np.where(summary["completed_trades"] > 0, summary["winning_trades"] / summary["completed_trades"], np.nan)
    bh_summary = (benchmark_df.groupby("sample", as_index=False)
                  .agg(etfs=("ticker", "nunique"), mean_cagr=("cagr", "mean"),
                       mean_total_return=("total_return", "mean"),
                       mean_max_drawdown=("max_drawdown", "mean")))
    summary.to_csv(reports / "kama_cloud_exit_audit_summary.csv", index=False)
    bh_summary.to_csv(reports / "kama_cloud_exit_audit_buy_hold_summary.csv", index=False)
    with (reports / "KAMA_CLOUD_EXIT_AUDIT.md").open("w") as f:
        f.write("# KAMA Cloud ELASTIC 2.0 — isolated exit audit\n\n")
        f.write("Exploratory, cost-free audit. All variants use the same ELASTIC 2.0 entry engine, ")
        f.write("same adjusted OHLC histories, same close-signal/next-open execution and same ETF eligibility. ")
        f.write("Only the green-phase exit rule changes. The final 30% is a chronological cold-start holdout; ")
        f.write("features retain their pre-split warm-up history. No thresholds were fitted on the holdout.\n\n")
        f.write("## Frozen exit variants\n\n")
        f.write("- A_sell_50pp: sell 50 percentage points of portfolio allocation at the first confirmed green contraction.\n")
        f.write("- B_sell_25pp_twice: sell 25 percentage points at each of up to two distinct confirmed green contractions.\n")
        f.write("- C_red_only: no partial green sale; exit the remaining position only on red confirmation.\n")
        f.write("- D_slope_accel_confirm: sell 50 percentage points at the first green contraction only when 5-session cloud-centre slope <= 0 and its 5-session acceleration < 0.\n- E_current_production: reproduce the current production exit: sell 50 percentage points only when position is at least 100%, once per green phase.\n\n")
        f.write("A green contraction is the first narrowing close after a local width peak, as already used by the project. ")
        f.write("The two 25pp sales are capped at the position actually held. No transaction costs or slippage are included. ")
        f.write("A completed trade is a flat-to-flat investment episode; an episode still open at sample end is excluded from trade win/loss counts.\n\n")
        f.write("## Strategy summary\n\n")
        f.write(summary.to_string(index=False, float_format=lambda x: f"{x:.4f}") + "\n\n")
        f.write("## Best and worst ETFs on the chronological holdout\n\n")
        holdout = strategy_df[strategy_df["sample"] == "holdout_30pct"]
        for variant in EXIT_VARIANTS:
            ranked = holdout[holdout["variant"] == variant].sort_values("cagr", ascending=False)
            f.write(f"### {variant}\n\n")
            if not ranked.empty:
                cols = ["ticker", "cagr", "total_return", "max_drawdown", "exposure", "transactions", "completed_trades", "winning_trades", "losing_trades"]
                f.write("Best 5:\n\n" + ranked[cols].head(5).to_string(index=False, float_format=lambda x: f"{x:.4f}") + "\n\n")
                f.write("Worst 5:\n\n" + ranked[cols].tail(5).sort_values("cagr").to_string(index=False, float_format=lambda x: f"{x:.4f}") + "\n\n")
        f.write("## Buy & hold benchmark\n\n")
        f.write(bh_summary.to_string(index=False, float_format=lambda x: f"{x:.4f}") + "\n\n")
        f.write("## Interpretation limits\n\n")
        f.write("Equal-weight ETF averages are descriptive, not a portfolio backtest. The 70/30 split is performed ")
        f.write("per ETF by time, with the holdout simulation reset to cash. Correlated ETFs and multiple comparisons ")
        f.write("remain; this audit cannot establish a robust edge by itself. A preferred exit must be replicated ")
        f.write("prospectively and with realistic costs before any production change.\n")
    print(summary.to_string(index=False))
    print("\nBUY & HOLD\n" + bh_summary.to_string(index=False))


if __name__ == "__main__":
    main()
