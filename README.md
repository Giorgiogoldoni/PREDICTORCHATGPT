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

## Modelli candidati successivi
KAMAL5, KAMA Cloud, Heikin Ashi, Chronos-3, TimesFM 2.5 e KiT saranno valutati solo dopo la stabilizzazione dei dati e del protocollo. Ensemble ammesso soltanto se migliora fuori campione.

## Stato
Il controllo qualità ha individuato anomalie su SPEQ.MI e una lacuna storica su NDIA.MI. I risultati numerici del primo artifact sono pertanto provvisori. **Nessun modello è validato** e il laboratorio non genera BUY/SELL.

## Struttura
- `data/`: universo e prezzi;
- `src/`: motori;
- `scripts/`: esecuzione e audit;
- `tests/`: test automatici;
- `docs/`: protocollo, universo, registro e stato;
- `reports/`: risultati riproducibili;
- `.github/workflows/`: automazioni.

---
Aggiornamento: 2026-12-14.
