from __future__ import annotations

"""KAMA CLOUD ELASTIC 2.0: cost-free comparison of staged RED Cloud entries.

The first 50% allocation is deployed as 1, 2 or 3 equal tranches. A tranche
is triggered only on a confirmed narrowing close; expansion pauses deployment.
The second 50% is added on GREEN confirmation. Existing exit logic is held
constant across variants. Signals at close t execute at next open.
"""

from pathlib import Path
import numpy as np
import pandas as pd

from predictorchatgpt.engine import kama
from predictorchatgpt.data_quality import eligible_price_paths

PERIODS = tuple(range(5, 100, 5))
MIN_BARS = 260
VARIANTS = {"single_50": 1, "two_25": 2, "three_equal": 3}


def build_signals(frame: pd.DataFrame) -> pd.DataFrame:
    x = frame.copy()
    x.index = pd.to_datetime(x.index)
    x = x.sort_index()
    x = x[~x.index.duplicated(keep="last")]
    for col in ("Open", "High", "Low", "Close"):
        x[col] = pd.to_numeric(x[col], errors="coerce")
    x = x.dropna(subset=["Open", "High", "Low", "Close"])
    x = x[(x[["Open", "High", "Low", "Close"]] > 0).all(axis=1)]
    close = x.Close.astype(float)
    if len(close) < MIN_BARS:
        return pd.DataFrame(index=x.index)
    cloud = pd.DataFrame({p: kama(close, er_window=p) for p in PERIODS})
    width = np.log(cloud.max(axis=1) / cloud.min(axis=1))
    slopes = np.log(cloud / cloud.shift(5))
    valid = slopes.notna().sum(axis=1) >= 15
    breadth = np.sign(slopes).mean(axis=1)
    colour = pd.Series(0, index=x.index, dtype=int)
    colour.loc[valid & (breadth >= .60)] = 1
    colour.loc[valid & (breadth <= -.60)] = -1
    # The first close below a previously confirmed local width maximum.
    first_narrow = ((width.shift(1) > width.shift(2)) &
                    (width < width.shift(1))).fillna(False)
    # Any later close that continues narrowing can trigger the next tranche.
    narrowing = (width < width.shift(1)).fillna(False)
    return pd.DataFrame({
        "open": x.Open, "close": close, "width": width, "colour": colour,
        "first_narrow": first_narrow, "narrowing": narrowing,
        "green_transition": ((colour == 1) & (colour.shift(1) != 1)).fillna(False),
        "red_transition": ((colour == -1) & (colour.shift(1) != -1)).fillna(False),
    })


def simulate(signals: pd.DataFrame, ticker: str, tranches: int):
    if signals.empty or len(signals) < 3:
        return {}, pd.DataFrame()
    position = 0.0
    tranche_count = 0
    phase_active = False
    contraction_sell_used = False
    returns, positions, events = [], [], []
    dates = list(signals.index)
    for i in range(2, len(signals) - 1):
        row = signals.iloc[i]
        old = position
        reason = None
        target = position
        colour = int(row.colour)

        if bool(row.green_transition):
            # Green adds the SECOND 50% sleeve to whatever was actually
            # accumulated during the red-contraction phase. Do not silently
            # top up unfilled red tranches: if only 25% was deployed in red,
            # green confirmation takes the position to 75%, not 100%.
            phase_active = False
            tranche_count = tranches
            contraction_sell_used = False
            target, reason = min(1.0, position + 0.5), "green_confirmation_add_50"
        elif bool(row.red_transition):
            phase_active = False
            tranche_count = 0
            contraction_sell_used = False
            if position > 0:
                target, reason = 0.0, "red_confirmation_exit"
        else:
            if colour == -1 and bool(row.first_narrow) and position < .5:
                phase_active = True
            if phase_active and colour == -1 and bool(row.narrowing) and tranche_count < tranches:
                tranche_count += 1
                target = min(.5, tranche_count * (.5 / tranches))
                reason = f"red_contraction_tranche_{tranche_count}_of_{tranches}"
                if tranche_count >= tranches:
                    phase_active = False
            # Symmetric partial de-risking on the first confirmed narrowing
            # during GREEN; red transition exits the rest.
            if colour == 1 and bool(row.first_narrow) and position >= 1.0 and not contraction_sell_used:
                target, reason = .5, "green_contraction_sell_50"
                contraction_sell_used = True

        fill = signals.iloc[i + 1]
        fill_price = float(fill.open)
        if reason and target != old:
            events.append({
                "ticker": ticker, "variant": next(k for k, v in VARIANTS.items() if v == tranches),
                "signal_date": dates[i], "execution_date": dates[i + 1],
                "reason": reason, "old_position": old, "new_position": target,
                "execution_open": fill_price, "tranche_count": tranche_count,
            })
            position = target

        overnight = old * (fill_price / float(row.close) - 1)
        intraday = position * (float(fill.close) / fill_price - 1)
        # Portfolio return is the weighted sum of the two legs. Multiplying
        # (1 + overnight) by (1 + intraday) incorrectly creates a cross-term.
        returns.append(overnight + intraday)
        positions.append(position)

    if not returns:
        return {}, pd.DataFrame(events)
    r = pd.Series(returns, dtype=float)
    equity = (1 + r).cumprod()
    years = max((pd.Timestamp(dates[-2]) - pd.Timestamp(dates[2])).days, 1) / 365.25
    dd = equity / equity.cummax() - 1
    stats = {
        "ticker": ticker, "variant": next(k for k, v in VARIANTS.items() if v == tranches),
        "tranches": tranches, "total_return": float(equity.iloc[-1] - 1),
        "cagr": float(equity.iloc[-1] ** (1 / years) - 1) if equity.iloc[-1] > 0 else np.nan,
        "max_drawdown": float(dd.min()), "exposure": float(np.mean(positions)),
        "transactions": len(events), "observations": len(r),
        "mean_position": float(np.mean(positions)),
    }
    return stats, pd.DataFrame(events)


def main():
    root = Path(__file__).resolve().parents[1]
    reports, prices = root / "reports", root / "data/prices"
    paths = eligible_price_paths(prices, reports / "data_coverage.csv")
    results, event_frames = [], []
    for path in paths:
        ticker = path.stem.replace("_", ".")
        frame = pd.read_csv(path, index_col=0, parse_dates=True)
        if not {"Open", "High", "Low", "Close"}.issubset(frame.columns):
            continue
        signals = build_signals(frame)
        if signals.empty:
            continue
        for n in VARIANTS.values():
            stats, events = simulate(signals, ticker, n)
            if stats:
                results.append(stats)
            if not events.empty:
                event_frames.append(events)
    detail = pd.DataFrame(results)
    events = pd.concat(event_frames, ignore_index=True) if event_frames else pd.DataFrame()
    detail.to_csv(reports / "kama_cloud_red_contraction_tranches_by_etf.csv", index=False)
    events.to_csv(reports / "kama_cloud_red_contraction_tranches_events.csv", index=False)
    summary = (detail.groupby("variant", as_index=False)
               .agg(etfs=("ticker", "nunique"), mean_cagr=("cagr", "mean"),
                    median_cagr=("cagr", "median"), mean_total_return=("total_return", "mean"),
                    mean_max_drawdown=("max_drawdown", "mean"), mean_exposure=("exposure", "mean"),
                    mean_transactions=("transactions", "mean")))
    summary.to_csv(reports / "kama_cloud_red_contraction_tranches_summary.csv", index=False)
    with (reports / "KAMA_CLOUD_RED_CONTRACTION_TRANCHES.md").open("w") as f:
        f.write("# KAMA CLOUD ELASTIC 2.0 — staged-entry comparison\n\n")
        f.write("Cost-free exploratory comparison. Signals are formed at close and executed at next open. ")
        f.write("All variants share identical colour rules and exits; only deployment of the first 50% differs. ")
        f.write("The second 50% is added on GREEN confirmation. If width expands, remaining red-phase tranches pause; ")
        f.write("they resume only on a later narrowing close while the cloud remains RED. GREEN confirmation supersedes ")
        f.write("any unfilled red-phase tranches and takes the position to 100%.\n\n")
        f.write("- single_50: all 50% on first confirmed red contraction.\n")
        f.write("- two_25 (KAMA CLOUD ELASTIC 2.0): 25% on first narrowing close, 25% on next narrowing close(s).\n")
        f.write("- three_equal: three equal tranches totalling 50%, each on a narrowing close.\n\n")
        f.write("## Equal-weight ETF summary (descriptive, in-sample)\n\n")
        if summary.empty:
            f.write("No results.")
        else:
            display = summary.copy()
            for col in ("mean_cagr", "median_cagr", "mean_total_return", "mean_max_drawdown", "mean_exposure"):
                display[col] = display[col].map(lambda x: f"{x:.2%}")
            display["mean_transactions"] = display["mean_transactions"].map(lambda x: f"{x:.1f}")
            f.write(display.to_string(index=False))
        f.write("\n\n## Limits\n\n")
        f.write("These are descriptive full-history ETF averages, not an out-of-sample portfolio test. ")
        f.write("Different exposure and timing can change CAGR and drawdown. No transaction costs are included, ")
        f.write("as requested. A preferred variant must be confirmed on a frozen chronological holdout and prospectively.\n")
    print(summary.to_string(index=False))


if __name__ == "__main__":
    main()
