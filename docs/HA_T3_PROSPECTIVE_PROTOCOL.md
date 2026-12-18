# Protocollo prospettico — Heikin Ashi + Tillson T3

Aggiornato: 18 dicembre 2026.

## Dati
Il workflow scarica Yahoo Finance con `auto_adjust=True` e conserva Open, High, Low e Close adjusted (Volume se disponibile). La normalizzazione appiattisce le colonne multi-index del download a singolo ticker. Le serie sono ammesse al test soltanto se il controllo qualità baseline le classifica `downloaded` o `downloaded_with_gaps`; le anomalie di prezzo, i gap gravi e gli storici insufficienti sono esclusi.

## Definizione congelata
- Heikin Ashi close = (Open + High + Low + Close) / 4.
- Heikin Ashi open iniziale = (Open + Close) / 2; successivamente = media del precedente HA open e precedente HA close.
- Tillson T3 applicato a HA close, lunghezza 5, volume factor 0,70, sei EMA ricorsive e coefficienti standard Tillson.
- Bullish (+1): HA close > T3 e T3 > T3 di cinque sedute prima.
- Bearish (-1): HA close < T3 e T3 < T3 di cinque sedute prima.
- Neutral (0): altrimenti.
- Ogni origine genera due orizzonti distinti, 10 e 20 sedute.

È una specifica sperimentale esplicita, non la replica di un eventuale script proprietario TradingView. Il fattore 0,70 e la lunghezza 5 sono congelati per questo esperimento; non vengono ottimizzati sul holdout.

## Registro e valutazione
Le indicazioni sono salvate separatamente in `archive/ha_t3_regime_ledger.csv`; gli esiti maturati in `archive/ha_t3_regime_evaluations.csv`; metriche in `reports/ha_t3_regime_prospective_metrics.csv`. Il valutatore riusa la procedura di maturazione a h barre del registro direzionale KAMA, con close adjusted e controlli su gap/salti. Le metriche comprendono coverage, directional accuracy, balanced accuracy e precisione bullish/bearish.

## Gate
Nessun uso operativo prima del 30/06/2027 e di almeno 100 origini maturate per orizzonte. Il filtro è distinto dalle previsioni quantitative di rendimento e non viene misurato con MAE come se producesse una stima percentuale.
