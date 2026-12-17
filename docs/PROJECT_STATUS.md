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

- Run #39 del 17/12/2026 completato con successo; artifact aggiornato al 17/12 e analisi estesa pubblicata in `docs/BASELINE_DIAGNOSTICS_2026-12-17.md`.
- Analisi su 945.984 righe: 34 ETF eleggibili, 79.002 target a 10 sedute e 78.662 a 20 sedute per modello.
- La media storica batte il MAE zero solo marginalmente (+1,28% skill a 10 sedute; +1,77% a 20), ma balanced accuracy 50,48%/50,71% e correlazione -0,011/-0,020: non è un predictor direzionale.
- Momentum 20, Momentum 60, KAMA slope e Donchian 20 peggiorano il MAE aggregato; nessun modello tecnico è promosso.
- La diagnostica non sovrapposta e quella recente confermano l'assenza di un vantaggio robusto.
- XDEQ.MI ha 18 gap >7 giorni, incluso 133 giorni; prima dell'esclusione definitiva va verificata la quotazione alternativa XDEQ.DE. NDIA.MI ha un gap di 2.530 giorni. SPEQ.MI resta bloccato per i salti di prezzo; VHYA.MI ha 207 barre.


## Nuovo modello sperimentale: Ridge walk-forward (17 dicembre 2026)

- Aggiunto `ridge_ml_10d` e `ridge_ml_20d` come modello supervisionato sperimentale.
- Input: rendimenti passati a 5/10/20/60 sedute, volatilità a 20/60 sedute, pendenza KAMA a 10/30 sedute e drawdown dai massimi a 20/60 sedute.
- Metodo: regressione Ridge con standardizzazione stimata solo sul campione di addestramento; finestra mobile massima 756 osservazioni e minimo 252 etichette già maturate.
- Vincolo temporale: alla data di previsione i, il campione di training include soltanto origini j per cui j+h <= i. Le etichette future non ancora osservabili sono escluse.
- Il modello viene valutato con gli stessi target e benchmark zero degli altri metodi; i risultati saranno disponibili nell'artifact del successivo run baseline.
- Stato: **ESPERIMENTO NON VALIDATO**. Nessuna ottimizzazione degli iperparametri sul campione di test, nessun segnale operativo e nessuna promozione automatica. Servono confronto walk-forward, holdout cronologico intatto, inferenza HAC/bootstrap a blocchi e controllo multiple testing.


### Esito Ridge run #46 — 17 dicembre 2026

- Run #46 completato con successo: test, audit dati, walk-forward e artifact tutti verdi.
- Ridge ML non supera il benchmark zero: skill MAE -7,80% a 10 sedute e -10,77% a 20; balanced accuracy 48,60%/49,19%.
- Sullo stesso sottoinsieme di date, Ridge perde contro zero; MAE migliore in 0/33 ETF a 10 sedute e 2/33 a 20.
- Anche dal 2025 Ridge resta peggiore del benchmark. Decisione: esperimento conservato ma **non promosso**.
- Dettaglio: [Risultati Ridge walk-forward](RIDGE_WALKFORWARD_RESULTS_2026-12-17.md).
