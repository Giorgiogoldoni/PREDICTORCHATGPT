from __future__ import annotations

"""Event-driven KAMA Cloud 50/50 strategy backtest.

Signals are formed at close t and filled at adjusted open t+1. The strategy has
no fixed holding horizon. All parameters are frozen in the companion protocol.
"""

from pathlib import Path
import numpy as np
import pandas as pd

from predictorchatgpt.engine import kama
from predictorchatgpt.data_quality import eligible_price_paths

PERIODS = tuple(range(5, 100, 5))
COSTS_BPS = (5, 10, 20)
MIN_BARS = 260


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
    x = x.dropna(subset=["Open", "High", "Low", "Close"])
    x = x[(x[["Open", "High", "Low", "Close"]] > 0).all(axis=1)]
    close = x["Close"].astype(float)
    if len(close) < MIN_BARS:
        return pd.DataFrame(index=x.index)

    cloud = pd.DataFrame({p: kama(close, er_window=p) for p in PERIODS})
    width = np.log(cloud.max(axis=1) / cloud.min(axis=1))
    # Confirm a local width maximum only on the following narrowing close.
    contraction = (
        (width.shift(1) > width.shift(2)) &
        (width < width.shift(1)) &
        width.notna() & width.shift(1).notna() & width.shift(2).notna()
    )
    # Match the project's 19-component KAMA Cloud regime: at least 60%
    # of valid component KAMAs must agree on their 5-session slope.
    component_slopes = np.log(cloud / cloud.shift(5))
    breadth = np.sign(component_slopes).mean(axis=1, skipna=True)
    valid_components = component_slopes.notna().sum(axis=1) >= 15
    colour = pd.Series(0, index=x.index, dtype=int)
    colour.loc[valid_components & (breadth >= 0.60)] = 1
    colour.loc[valid_components & (breadth <= -0.60)] = -1
    transition_green = (colour == 1) & (colour.shift(1) != 1)
    transition_red = (colour == -1) & (colour.shift(1) != -1)
    return pd.DataFrame({
        "open": x["Open"], "close": close, "width": width,
        "colour": colour, "contraction": contraction.fillna(False),
        "transition_green": transition_green.fillna(False),
        "transition_red": transition_red.fillna(False),
    })


def simulate(signals: pd.DataFrame, ticker: str, cost_bps: float = 10) -> tuple[pd.DataFrame, dict]:
    """Execute close-generated target changes at next open; position is 0, .5 or 1."""
    if signals.empty or len(signals) < 3:
        return pd.DataFrame(), {}
    position = 0.0
    contraction_used = False
    events, daily = [], []
    dates = list(signals.index)
    cost_rate = cost_bps / 10_000.0

    # Decision at close i; fill at open i+1. Last bar has no executable next open.
    for i in range(2, len(signals) - 1):
        row = signals.iloc[i]
        colour = int(row["colour"])
        old_position = position
        reason = None
        target = position

        # A fresh phase begins on a non-neutral colour transition.
        if bool(row["transition_green"]):
            contraction_used = False
            if position == 0.0:
                target, reason = 0.5, "green_confirmation_buy_50"
            elif position == 0.5:
                target, reason = 1.0, "green_confirmation_buy_50"
        elif bool(row["transition_red"]):
            contraction_used = False
            if position > 0:
                target, reason = 0.0, "red_confirmation_exit_remaining"
        elif bool(row["contraction"]) and not contraction_used:
            if colour == -1 and position == 0.0:
                target, reason = 0.5, "red_cloud_contraction_buy_50"
                contraction_used = True
            elif colour == 1 and position == 1.0:
                target, reason = 0.5, "green_cloud_contraction_sell_50"
                contraction_used = True

        fill_date = dates[i + 1]
        fill_price = float(signals.iloc[i + 1]["open"])
        if reason is not None and target != old_position:
            traded_fraction = abs(target - old_position)
            cost = traded_fraction * cost_rate
            events.append({
                "ticker": ticker, "signal_date": dates[i], "execution_date": fill_date,
                "reason": reason, "old_position": old_position, "new_position": target,
                "execution_open": fill_price, "traded_fraction": traded_fraction,
                "cost_fraction_of_nav": cost,
            })
            position = target

        # Mark the old position from close t to next open, then the new
        # position from next open to next close. This respects next-open fills.
        prior_close = float(row["close"])
        next_close = float(signals.iloc[i + 1]["close"])
        overnight = (fill_price / prior_close - 1.0) * old_position
        intraday = (next_close / fill_price - 1.0) * position
        gross = (1.0 + overnight) * (1.0 + intraday) - 1.0
        turnover_cost = sum(e["cost_fraction_of_nav"] for e in events if e["execution_date"] == fill_date)
        daily.append({
            "ticker": ticker, "date": fill_date, "position": position,
            "gross_return": gross, "cost": turnover_cost,
            "net_return": gross - turnover_cost,
        })

    daily_frame = pd.DataFrame(daily)
    event_frame = pd.DataFrame(events)
    if daily_frame.empty:
        return event_frame, {}
    daily_frame["equity"] = (1 + daily_frame["net_return"]).cumprod()
    total_days = max((pd.Timestamp(daily_frame.date.max()) - pd.Timestamp(daily_frame.date.min())).days, 1)
    years = total_days / 365.25
    final_equity = float(daily_frame.equity.iloc[-1])
    cagr = final_equity ** (1 / years) - 1 if final_equity > 0 and years > 0 else np.nan
    vol = float(daily_frame.net_return.std(ddof=1) * np.sqrt(252)) if len(daily_frame) > 1 else np.nan
    drawdown = daily_frame.equity / daily_frame.equity.cummax() - 1
    stats = {
        "ticker": ticker, "cost_bps_per_side": cost_bps,
        "total_return": final_equity - 1, "cagr": cagr, "annualized_volatility": vol,
        "max_drawdown": float(drawdown.min()),
        "exposure": float(daily_frame.position.mean()),
        "turnover": float(event_frame.traded_fraction.sum()) if not event_frame.empty else 0.0,
        "transactions": len(event_frame),
        "win_day_rate": float((daily_frame.net_return > 0).mean()),
        "observations": len(daily_frame),
    }
    return event_frame, stats


def simulate_colour_only(signals: pd.DataFrame, ticker: str, cost_bps: float = 10) -> dict:
    """Benchmark: 100% on GREEN transition, flat on RED transition."""
    if signals.empty or len(signals) < 3:
        return {}
    position, daily_returns, positions, turnover = 0.0, [], [], 0.0
    cost_rate = cost_bps / 10_000
    for i in range(2, len(signals) - 1):
        row = signals.iloc[i]
        old_position = position
        target = position
        if bool(row["transition_green"]):
            target = 1.0
        elif bool(row["transition_red"]):
            target = 0.0
        traded = abs(target - position)
        cost = traded * cost_rate
        position = target
        nxt = signals.iloc[i + 1]
        prior_close = float(row.close)
        overnight = old_position * (float(nxt.open) / prior_close - 1)
        intraday = target * (float(nxt.close) / float(nxt.open) - 1)
        daily_returns.append((1 + overnight) * (1 + intraday) - 1 - cost)
        positions.append(position)
        turnover += traded
    if not daily_returns:
        return {}
    r = pd.Series(daily_returns)
    equity = (1 + r).cumprod()
    dd = equity / equity.cummax() - 1
    days = max((signals.index[-2] - signals.index[2]).days, 1)
    years = days / 365.25
    return {
        "ticker": ticker, "cost_bps_per_side": cost_bps,
        "total_return": float(equity.iloc[-1] - 1),
        "cagr": float(equity.iloc[-1] ** (1 / years) - 1) if equity.iloc[-1] > 0 else np.nan,
        "annualized_volatility": float(r.std(ddof=1) * np.sqrt(252)) if len(r) > 1 else np.nan,
        "max_drawdown": float(dd.min()), "exposure": float(np.mean(positions)),
        "turnover": turnover, "transactions": int(np.count_nonzero(np.diff([0] + positions))),
        "win_day_rate": float((r > 0).mean()), "observations": len(r),
    }


def main() -> None:
    root = Path(__file__).resolve().parents[1]
    reports, prices = root / "reports", root / "data/prices"
    paths = eligible_price_paths(prices, reports / "data_coverage.csv")
    staged, benchmark, event_parts = [], [], []
    for path in paths:
        ticker = path.stem.replace("_", ".")
        frame = pd.read_csv(path, index_col=0, parse_dates=True)
        if not {"Open", "High", "Low", "Close"}.issubset(frame.columns):
            continue
        signals = build_signals(frame)
        if signals.empty:
            continue
        for cost in COSTS_BPS:
            events, stats = simulate(signals, ticker, cost)
            if stats:
                staged.append(stats)
            base = simulate_colour_only(signals, ticker, cost)
            if base:
                benchmark.append(base)
            if cost == 10 and not events.empty:
                event_parts.append(events)
    staged_df, benchmark_df = pd.DataFrame(staged), pd.DataFrame(benchmark)
    events_df = pd.concat(event_parts, ignore_index=True) if event_parts else pd.DataFrame()
    staged_df.to_csv(reports / "kama_cloud_50_50_staged_by_etf.csv", index=False)
    benchmark_df.to_csv(reports / "kama_cloud_50_50_colour_only_by_etf.csv", index=False)
    events_df.to_csv(reports / "kama_cloud_50_50_event_ledger.csv", index=False)

    comparison = []
    for cost in COSTS_BPS:
        a = staged_df[staged_df.cost_bps_per_side == cost] if not staged_df.empty else pd.DataFrame()
        b = benchmark_df[benchmark_df.cost_bps_per_side == cost] if not benchmark_df.empty else pd.DataFrame()
        if a.empty or b.empty:
            continue
        joined = a.merge(b, on="ticker", suffixes=("_staged", "_colour"))
        for metric in ("cagr", "total_return", "max_drawdown", "exposure", "turnover"):
            delta = joined[f"{metric}_staged"] - joined[f"{metric}_colour"]
            comparison.append({
                "cost_bps_per_side": cost, "metric": metric,
                "etfs": len(joined), "staged_equal_weight_mean": float(joined[f"{metric}_staged"].mean()),
                "colour_only_equal_weight_mean": float(joined[f"{metric}_colour"].mean()),
                "mean_difference_staged_minus_colour": float(delta.mean()),
                "median_difference": float(delta.median()),
                "etfs_staged_better": int((delta > 0).sum()) if metric != "max_drawdown" else int((delta > 0).sum()),
            })
    comparison_df = pd.DataFrame(comparison)
    comparison_df.to_csv(reports / "kama_cloud_50_50_comparison.csv", index=False)
    with (reports / "KAMA_CLOUD_50_50_BACKTEST.md").open("w") as f:
        f.write("# KAMA Cloud 50/50 — historical exploratory backtest\n\n")
        f.write("Signals at close, executed at next adjusted open. No fixed holding horizon. ")
        f.write("Adjusted OHLC comes from the repository's auto_adjust download. ")
        f.write("Costs are charged on traded position fraction at 5/10/20 bps per side. ")
        f.write("This is an exploratory historical test, not prospective validation.\n\n")
        f.write(f"- Eligible ETF files: {len(paths)}\n- ETF results: {staged_df.ticker.nunique() if not staged_df.empty else 0}\n")
        f.write("- Cloud contraction: first close after a local maximum in the log-width of KAMA(5..95).\n")
        f.write("- Colour: 19-component KAMA breadth; GREEN when at least 60% of valid 5-session slopes are positive, RED when at least 60% are negative; at least 15 valid components required.\n\n")
        f.write("## Equal-weight ETF comparison\n\n")
        if comparison_df.empty:
            f.write("No comparable ETF results were produced.\n")
        else:
            f.write(comparison_df.to_string(index=False, float_format=lambda x: f"{x:.4f}"))
            f.write("\n\n")
        f.write("## Interpretation limits\n\n")
        f.write("The test uses the same historical data to define and assess the hypothesis; ")
        f.write("it is not out-of-sample. The execution model captures next-open to same-day-close ")
        f.write("returns and models close-to-next-open exposure at the old position, then next-open-to-close exposure at the new position. ")
        f.write("The equal-weight ETF mean is descriptive, not a portfolio backtest. ")
        f.write("No strategy promotion is justified without a frozen prospective test.\n")
    print(f"Eligible histories: {len(paths)}; staged ETF results: {staged_df.ticker.nunique() if not staged_df.empty else 0}")
    print(comparison_df.to_string(index=False) if not comparison_df.empty else "No comparison rows")


if __name__ == "__main__":
    main()
