# PREDICTORCHATGPT
### ETF Forecasting Research Laboratory

Laboratorio indipendente per studiare e validare previsioni quantitative su ETF. Il progetto non produce segnali operativi e non alimenta altri repository.

## Obiettivo e perimetro
Valutare modelli predittivi a **10 e 20 sedute future**, separatamente per ETF e categoria, in modo causale e fuori campione. Gli orizzonti 5 e 60 sedute sono esclusi.

## Principi
- Universo definito prima dei test; categorie factor, geografici, tematici, globali e settoriali.
- Walk-forward cronologico, controlli anti-leakage e holdout finale intatto.
- Benchmark: rendimento zero, media storica, momentum semplice.
- Metriche di errore e direzionali; gestione della sovrapposizione e multiple testing.
- Nessuna selezione ex post degli ETF e nessuna promozione sulla base di risultati in-sample.

## Universo ETF
Il nucleo comprende 22 ETF FactorChatGPT e 16 strumenti supplementari. Ticker, venue e copertura del supplemento restano da verificare. Dettagli: [docs/UNIVERSE.md](docs/UNIVERSE.md).

## Motore baseline e controllo qualità
Confronta rendimento zero, media storica, momentum 20/60, pendenza KAMA e Donchian 20. Produce MAE, RMSE, skill rispetto alla baseline zero, metriche direzionali e copertura. Prima del backtest, distingue salti giornalieri >=50% da lacune storiche superiori a 7 giorni. ETF con anomalie non risolte sono esclusi dalle metriche, senza correzioni automatiche.

Documentazione: [docs/BASELINE_ENGINE.md](docs/BASELINE_ENGINE.md).

## Stato
Ultimo audit: **17 dicembre 2026**. Il workflow baseline #46 è completato; il nuovo Ridge walk-forward è stato testato ma respinto perché peggiore del benchmark zero. Nessun modello ha ancora dimostrato capacità predittiva affidabile a 10 o 20 sedute. La media storica migliora il MAE solo marginalmente ma non supera i controlli direzionali; le baseline tecniche testate peggiorano il MAE rispetto alla previsione zero. **Nessun modello è validato** e il laboratorio non genera BUY/SELL.

Dettagli e metriche: [Audit baseline 17 dicembre 2026](docs/BASELINE_AUDIT_2026-12-17.md). [Diagnostica estesa per ETF, categoria e campioni non sovrapposti](docs/BASELINE_DIAGNOSTICS_2026-12-17.md). Risultati Ridge: [docs/RIDGE_WALKFORWARD_RESULTS_2026-12-17.md](docs/RIDGE_WALKFORWARD_RESULTS_2026-12-17.md). Stato e prossimi gate: [docs/PROJECT_STATUS.md](docs/PROJECT_STATUS.md).

## Modelli candidati successivi
KAMAL5, KAMA Cloud, Heikin Ashi, PMA, NLMS, Chronos-3, TimesFM 2.5 e KiT saranno valutati solo dopo la stabilizzazione dei dati e del protocollo. Ensemble ammesso soltanto se migliora fuori campione.

## Struttura
- `data/`: universo e prezzi;
- `src/`: motori;
- `scripts/`: esecuzione e audit;
- `tests/`: test automatici;
- `docs/`: protocollo, universo, registro e stato;
- `reports/`: risultati riproducibili nell'artifact dei workflow;
- `.github/workflows/`: automazioni.

---
Aggiornamento: 2026-12-17.
