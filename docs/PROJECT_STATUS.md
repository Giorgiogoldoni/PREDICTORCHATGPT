# Stato del progetto

Aggiornato il 17 dicembre 2026.

- Repository autonomo: tutta la ricerca sui predictor resta in PREDICTORCHATGPT; nessuna integrazione operativa in BIGCHATGPT o altri repository.
- Universo iniziale: 38 ETF / 38 ISIN distinti. Restano da verificare ticker, venue, copertura e corporate action.
- Perimetro: esclusivamente **10 e 20 sedute future**.
- Workflow baseline run #37 completato con successo il 17/12/2026 alle 00:06 UTC: test, audit dati, walk-forward e upload artifact tutti verdi.
- Copertura del run: 24 ETF senza flag; 10 con warning di gap ordinari; 3 bloccati per anomalia/gap grave; 1 con storico insufficiente.
- SPEQ.MI: due salti giornalieri anomali; sospeso dalle metriche, nessuna correzione automatica.
- XDEQ.MI: gap storico grave; sospeso in attesa di verifica.
- NDIA.MI: 148 barre e lacuna pluriennale; sospeso in attesa di verifica.
- VHYA.MI: 205 prezzi validi, sotto la soglia minima di 253.
- I gap ordinari >7 giorni restano warning e non sono trattati come rendimenti giornalieri.
- L'audit del 17/12 mostra che la media storica riduce il MAE rispetto allo zero solo marginalmente (skill medio +1,64% a 10 sedute e +2,95% a 20); balanced accuracy sotto il 50% e correlazione negativa. Momentum, KAMA slope e Donchian peggiorano il MAE aggregato.
- Un controllo diagnostico non sovrapposto, su tutte le fasi possibili, conferma che la media storica non dimostra capacità direzionale.
- **Nessun predictor è validato e nessun BUY/SELL viene prodotto.**

## Prossimi gate

1. Verifica tecnica di ticker/venue, corporate action e serie bloccate.
2. Controlli anti-leakage ampliati e test unitari sui confini temporali.
3. Inferenza con campioni non sovrapposti/HAC ed embargo.
4. Holdout cronologico intatto e correzione multiple testing.
5. Solo dopo, valutazione separata di KAMAL5, KAMA Cloud, Heikin Ashi, PMA, NLMS e foundation model.

Risultati completi: [Audit baseline 17 dicembre 2026](BASELINE_AUDIT_2026-12-17.md).
