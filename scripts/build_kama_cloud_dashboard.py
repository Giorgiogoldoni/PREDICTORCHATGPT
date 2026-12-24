from __future__ import annotations

"""Build the public KAMA CLOUD ELASTIC 2.0 live dashboard data from the latest adjusted ETF bars."""

import json
from pathlib import Path
import numpy as np
import pandas as pd

from predictorchatgpt.engine import kama
from predictorchatgpt.data_quality import eligible_price_paths

PERIODS = tuple(range(5, 100, 5))
ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "dashboard"
CHART_BARS = 180


def cloud_frame(frame: pd.DataFrame) -> pd.DataFrame:
    x = frame.copy()
    x.index = pd.to_datetime(x.index)
    x = x.sort_index()
    x = x[~x.index.duplicated(keep="last")]
    close = pd.to_numeric(x["Close"], errors="coerce").dropna().astype(float)
    close = close[(close > 0) & np.isfinite(close)]
    cloud = pd.DataFrame({p: kama(close, er_window=p) for p in PERIODS})
    slopes = np.log(cloud / cloud.shift(5))
    valid_n = slopes.notna().sum(axis=1)
    breadth = (slopes > 0).sum(axis=1) / valid_n.replace(0, np.nan)
    bearish = (slopes < 0).sum(axis=1) / valid_n.replace(0, np.nan)
    colour = pd.Series(0, index=close.index, dtype=int)
    colour.loc[(valid_n >= 15) & (breadth >= .60)] = 1
    colour.loc[(valid_n >= 15) & (bearish >= .60)] = -1
    top, bottom = cloud.max(axis=1), cloud.min(axis=1)
    width = np.log(top / bottom)
    width_delta = width.diff()
    first_narrow = ((width.shift(1) > width.shift(2)) & (width < width.shift(1))).fillna(False)
    narrowing = (width < width.shift(1)).fillna(False)
    slope = (np.log(top / top.shift(5)) + np.log(bottom / bottom.shift(5))) / 2.0
    velocity = slope.diff(5)
    green_transition = ((colour == 1) & (colour.shift(1) != 1)).fillna(False)
    red_transition = ((colour == -1) & (colour.shift(1) != -1)).fillna(False)

    # Reconstruct the exact ELASTIC 2.0 allocation path, including the
    # experimental E exit rule. A green transition ADDS 50 percentage points
    # to the position actually held; it does not overwrite it with 100%.
    theoretical = pd.Series(0.0, index=close.index)
    red_tranches = 0
    red_phase_active = False
    green_contraction_sold = False
    position = 0.0
    for i, dt in enumerate(close.index):
        c = int(colour.iloc[i])
        if bool(green_transition.iloc[i]):
            red_phase_active = False
            red_tranches = 2
            green_contraction_sold = False
            position = min(1.0, position + .50)
        elif bool(red_transition.iloc[i]):
            red_phase_active = False
            red_tranches = 0
            green_contraction_sold = False
            position = 0.0
        else:
            if c == -1 and bool(first_narrow.iloc[i]) and position < .50:
                red_phase_active = True
            if red_phase_active and c == -1 and bool(narrowing.iloc[i]) and red_tranches < 2:
                red_tranches += 1
                position = min(.50, red_tranches * .25)
                if red_tranches >= 2:
                    red_phase_active = False
            if (c == 1 and bool(first_narrow.iloc[i]) and position >= 1.0
                    and not green_contraction_sold):
                position = max(0.0, position - .50)
                green_contraction_sold = True
        theoretical.iloc[i] = position

    return pd.DataFrame({
        "close": close, "top": top, "bottom": bottom, "width": width,
        "width_delta": width_delta, "colour": colour, "first_narrow": first_narrow,
        "narrowing": narrowing, "slope": slope, "velocity": velocity,
        "green_transition": green_transition, "red_transition": red_transition,
        "theoretical": theoretical,
    }).dropna(subset=["top", "bottom"])


def main():
    reports = ROOT / "reports"
    OUT.mkdir(exist_ok=True)
    (OUT / "charts").mkdir(exist_ok=True)
    coverage_path = reports / "data_coverage.csv"
    paths = eligible_price_paths(ROOT / "data/prices", coverage_path)
    rows = []
    for path in paths:
        ticker = path.stem.replace("_", ".")
        frame = pd.read_csv(path, index_col=0, parse_dates=True)
        if "Close" not in frame or len(frame) < 260:
            continue
        data = cloud_frame(frame)
        if data.empty:
            continue
        last = data.iloc[-1]
        previous = data.iloc[-2] if len(data) > 1 else last
        colour = int(last["colour"])
        colour_label = "VERDE" if colour == 1 else "ROSSA" if colour == -1 else "NEUTRA"
        narrowing_5 = int((data["width"].diff().tail(5) < 0).sum())
        if colour == -1 and narrowing_5 >= 1:
            phase = "Restringimento rosso"
        elif colour == -1:
            phase = "Nuvola rossa in attesa"
        elif colour == 1 and bool(last["green_transition"]):
            phase = "Conferma verde"
        elif colour == 1 and narrowing_5 >= 1:
            phase = "Nuvola verde in restringimento"
        elif colour == 1:
            phase = "Nuvola verde"
        else:
            phase = "Neutrale / transizione"
        allocation = float(last["theoretical"])
        entry_state = ("100% teorico" if allocation >= .999 else
                       "75% teorico" if allocation >= .749 else
                       "50% teorico" if allocation >= .499 else
                       "25% teorico" if allocation >= .249 else "0% teorico")
        recent = data.tail(CHART_BARS)
        chart_points = []
        for dt, r in recent.iterrows():
            chart_points.append([
                dt.strftime("%Y-%m-%d"), round(float(r.close), 6),
                round(float(r.top), 6), round(float(r.bottom), 6), int(r.colour),
                round(float(r.width), 7),
            ])
        rows.append({
            "ticker": ticker, "last_date": data.index[-1].strftime("%Y-%m-%d"),
            "close": round(float(last.close), 6), "colour": colour,
            "colour_label": colour_label, "phase": phase,
            "width": round(float(last.width), 6),
            "width_change_5d": round(float(data.width.iloc[-1] - data.width.iloc[-6]), 7) if len(data) > 5 else None,
            "width_change_1d": round(float(last.width_delta), 7),
            "slope": round(float(last.slope), 7),
            "velocity": round(float(last.velocity), 7) if pd.notna(last.velocity) else None,
            "narrowing_days_5": narrowing_5,
            "first_narrow": bool(last.first_narrow),
            "theoretical_allocation": round(allocation, 2),
            "entry_state": entry_state,
            "chart": chart_points,
        })
    rows.sort(key=lambda r: (r["colour"], r["phase"], r["ticker"]))
    payload = {
        "model": "KAMA CLOUD ELASTIC 2.0",
        "updated_at": pd.Timestamp.now(tz="UTC").isoformat(),
        "count": len(rows),
        "chart_bars": CHART_BARS,
        "method_note": "Stato calcolato su prezzi adjusted alla data dell'ultima seduta disponibile. Allocazione teorica del ciclo, non posizione reale del portafoglio.",
        "items": rows,
    }
    (OUT / "kama_cloud_current.json").write_text(json.dumps(payload, ensure_ascii=False, separators=(",", ":")))
    print(f"Dashboard KAMA Cloud: {len(rows)} ETF aggiornati; ultima seduta: {max((r['last_date'] for r in rows), default='n/d')}")


if __name__ == "__main__":
    main()
