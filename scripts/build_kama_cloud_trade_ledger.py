from __future__ import annotations

"""Publish a daily, price-level transaction ledger for KAMA CLOUD ELASTIC 2.0.

Uses the frozen E_current_production exit variant from the full-history audit.
Signals are already executed at the next available session open in the audit.
"""

from pathlib import Path
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
START_DATE = pd.Timestamp("2026-12-01")
VARIANT = "E_current_production"


def load_last_close(ticker: str) -> tuple[str | None, float | None]:
    path = ROOT / "data/prices" / (ticker.replace(".", "_") + ".csv")
    if not path.exists():
        return None, None
    frame = pd.read_csv(path, index_col=0, parse_dates=True)
    if "Close" not in frame:
        return None, None
    close = pd.to_numeric(frame["Close"], errors="coerce").dropna()
    close = close[close > 0]
    if close.empty:
        return None, None
    return pd.Timestamp(close.index[-1]).strftime("%Y-%m-%d"), float(close.iloc[-1])


def markdown_table(frame: pd.DataFrame) -> str:
    headers = [str(c) for c in frame.columns]
    lines = ["| " + " | ".join(headers) + " |",
             "| " + " | ".join("---" for _ in headers) + " |"]
    for row in frame.itertuples(index=False, name=None):
        values = [str(v).replace("|", "\\|").replace("\\n", " ") for v in row]
        lines.append("| " + " | ".join(values) + " |")
    return "\\n".join(lines)


def main() -> None:
    reports = ROOT / "reports"
    events_path = reports / "kama_cloud_exit_audit_events.csv"
    if not events_path.exists():
        raise FileNotFoundError(f"Missing audit ledger: {events_path}")

    events = pd.read_csv(events_path)
    events = events[(events["variant"] == VARIANT) & (events["sample"] == "full_history")].copy()
    if events.empty:
        raise RuntimeError(f"No events found for {VARIANT}/full_history")
    events["execution_date"] = pd.to_datetime(events["execution_date"])
    events["signal_date"] = pd.to_datetime(events["signal_date"])
    events = events.sort_values(["ticker", "execution_date", "signal_date"]).reset_index(drop=True)

    # Reconstruct each ETF's average cost and live allocation from the beginning
    # of its available history, then publish only changes executed from START_DATE.
    transactions: list[dict] = []
    open_positions: list[dict] = []
    for ticker, group in events.groupby("ticker", sort=True):
        allocation = 0.0
        average_cost: float | None = None
        for row in group.itertuples(index=False):
            old = float(row.old_position)
            new = float(row.new_position)
            price = float(row.execution_open)
            delta = new - old
            if delta > 1e-9:
                total = old + delta
                average_cost = price if old <= 1e-9 or average_cost is None else (
                    average_cost * old + price * delta
                ) / total
                operation = "ACQUISTO"
                entry_price = price
                exit_price = None
                realized_pct = None
            elif delta < -1e-9:
                operation = "VENDITA TOTALE" if new <= 1e-9 else "VENDITA PARZIALE"
                entry_price = average_cost
                exit_price = price
                realized_pct = (price / average_cost - 1.0) if average_cost else None
                if new <= 1e-9:
                    average_cost = None
            else:
                continue

            if row.execution_date >= START_DATE:
                transactions.append({
                    "ticker": ticker,
                    "data_segnale": row.signal_date.strftime("%Y-%m-%d"),
                    "data_esecuzione": row.execution_date.strftime("%Y-%m-%d"),
                    "operazione": operation,
                    "motivo": row.reason,
                    "variazione_posizione_pp": round(delta * 100, 2),
                    "posizione_prima_pct": round(old * 100, 2),
                    "posizione_dopo_pct": round(new * 100, 2),
                    "prezzo_entrata": round(entry_price, 6) if entry_price is not None else None,
                    "prezzo_uscita": round(exit_price, 6) if exit_price is not None else None,
                    "rendimento_realizzato_pct": round(realized_pct * 100, 3) if realized_pct is not None else None,
                    "valuta": "valuta di quotazione del ticker",
                })
            allocation = new

        if allocation > 1e-9 and average_cost is not None:
            last_date, last_close = load_last_close(ticker)
            open_positions.append({
                "ticker": ticker,
                "posizione_aperta_pct": round(allocation * 100, 2),
                "prezzo_medio_entrata": round(average_cost, 6),
                "ultima_data_prezzo": last_date,
                "ultimo_prezzo": round(last_close, 6) if last_close is not None else None,
                "rendimento_latente_pct": round((last_close / average_cost - 1.0) * 100, 3)
                    if last_close is not None else None,
            })

    tx = pd.DataFrame(transactions)
    if tx.empty:
        tx = pd.DataFrame(columns=[
            "ticker", "data_segnale", "data_esecuzione", "operazione", "motivo",
            "variazione_posizione_pp", "posizione_prima_pct", "posizione_dopo_pct",
            "prezzo_entrata", "prezzo_uscita", "rendimento_realizzato_pct", "valuta"
        ])
    tx = tx.sort_values(["data_esecuzione", "ticker", "operazione"])
    open_df = pd.DataFrame(open_positions).sort_values("ticker") if open_positions else pd.DataFrame()

    tx.to_csv(reports / "kama_cloud_trade_ledger.csv", index=False)
    open_df.to_csv(reports / "kama_cloud_open_positions.csv", index=False)

    latest_data = max((x for x in open_df.get("ultima_data_prezzo", pd.Series(dtype=str)).dropna()), default="n/d")
    md = [
        "# KAMA CLOUD ELASTIC 2.0 — registro entrate e uscite",
        "",
        f"**Periodo pubblicato:** dal {START_DATE:%d/%m/%Y} all'ultima seduta disponibile.  ",
        f"**Variante:** {VARIANT}. **Ultimo prezzo disponibile sulle posizioni aperte:** {latest_data}.",
        "",
        "Prezzi di esecuzione all'apertura della seduta successiva al segnale confermato in chiusura. "
        "Il prezzo di entrata sulle righe di vendita è il costo medio ponderato della posizione prima della vendita; "
        "il prezzo di uscita è il prezzo effettivo simulato di esecuzione. Rendimento realizzato per vendita "
        "calcolato rispetto a tale costo medio, senza commissioni, spread o slippage.",
        "",
        "## Operazioni dal 1 dicembre 2026",
        "",
    ]
    if tx.empty:
        md.append("Nessuna operazione nel periodo.")
    else:
        display = tx.copy()
        for col in ["prezzo_entrata", "prezzo_uscita"]:
            display[col] = display[col].map(lambda v: "—" if pd.isna(v) else f"{v:.4f}")
        display["rendimento_realizzato_pct"] = display["rendimento_realizzato_pct"].map(
            lambda v: "—" if pd.isna(v) else f"{v:+.2f}%"
        )
        display["variazione_posizione_pp"] = display["variazione_posizione_pp"].map(lambda v: f"{v:+.0f} pp")
        display["posizione_prima_pct"] = display["posizione_prima_pct"].map(lambda v: f"{v:.0f}%")
        display["posizione_dopo_pct"] = display["posizione_dopo_pct"].map(lambda v: f"{v:.0f}%")
        display = display.rename(columns={
            "ticker": "ETF", "data_segnale": "Segnale", "data_esecuzione": "Esecuzione",
            "operazione": "Operazione", "motivo": "Regola", "variazione_posizione_pp": "Delta",
            "posizione_prima_pct": "Posizione prima", "posizione_dopo_pct": "Posizione dopo",
            "prezzo_entrata": "Prezzo entrata/costo medio", "prezzo_uscita": "Prezzo uscita",
            "rendimento_realizzato_pct": "Rendimento realizzato",
        })
        md.append(markdown_table(display.drop(columns=["valuta"])))
    md.extend(["", "## Posizioni ancora aperte", ""])
    if open_df.empty:
        md.append("Nessuna posizione aperta alla fine dell'ultima seduta.")
    else:
        display = open_df.rename(columns={
            "ticker": "ETF", "posizione_aperta_pct": "Posizione",
            "prezzo_medio_entrata": "Prezzo medio entrata", "ultima_data_prezzo": "Data ultimo prezzo",
            "ultimo_prezzo": "Ultimo prezzo", "rendimento_latente_pct": "Rendimento latente",
        }).copy()
        display["Posizione"] = display["Posizione"].map(lambda v: f"{v:.0f}%")
        for col in ["Prezzo medio entrata", "Ultimo prezzo"]:
            display[col] = display[col].map(lambda v: "—" if pd.isna(v) else f"{v:.4f}")
        display["Rendimento latente"] = display["Rendimento latente"].map(
            lambda v: "—" if pd.isna(v) else f"{v:+.2f}%"
        )
        md.append(markdown_table(display))
    md.extend([
        "",
        "## Note metodologiche",
        "",
        "- Le posizioni e i prezzi medi sono ricostruiti ripercorrendo l'intero storico disponibile, così le vendite di dicembre includono il costo delle tranche eventualmente acquistate prima del 1 dicembre.",
        "- Le righe di vendita parziale mantengono il costo medio della quota residua; una chiusura azzera la posizione e il relativo costo.",
        "- Il registro non rappresenta operazioni realmente impartite né un portafoglio personale.",
        "- Dati adjusted e prezzi nella valuta di quotazione del singolo ETF; non sono convertiti in euro.",
        "- La regola di uscita è la variante E sperimentale; costi e slippage non sono inclusi.",
        "",
    ])
    (ROOT / "docs" / "KAMA_CLOUD_TRADE_LEDGER.md").write_text("\n".join(md), encoding="utf-8")
    print(f"Ledger pubblicato: {len(tx)} movimenti; {len(open_df)} posizioni aperte; ultimo prezzo {latest_data}")


if __name__ == "__main__":
    main()
