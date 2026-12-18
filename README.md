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
Ultimo audit: **17 dicembre 2026**. I workflow baseline #48, quality #68 e Pages #51 sono completati con successo. Il Ridge walk-forward è stato testato ma respinto perché peggiore del benchmark zero. Il confronto paired del run #48 conferma che Ridge e Momentum 60 peggiorano l'errore rispetto allo zero; la historical mean non mostra un vantaggio statisticamente distinguibile. Nessun modello è validato e il laboratorio non genera BUY/SELL.

Il nuovo registro prospettico immutabile è in implementazione: il workflow archivia la prima previsione per ETF/data/orizzonte/modello, con fingerprint del motore e provenienza. Il periodo holdout non è dichiarato avviato finché un run non termina con successo e committa il registro. Protocollo: [holdout prospettico](docs/PROSPECTIVE_HOLDOUT_PROTOCOL.md).\n\nDettagli: [Audit baseline](docs/BASELINE_AUDIT_2026-12-17.md). [Diagnostica estesa](docs/BASELINE_DIAGNOSTICS_2026-12-17.md). [Risultati Ridge](docs/RIDGE_WALKFORWARD_RESULTS_2026-12-17.md). [Inferenza paired HAC/bootstrap run #48](docs/PAIRED_INFERENCE_RUN48_2026-12-17.md). [Stato e prossimi gate](docs/PROJECT_STATUS.md).

## Screening KAMA5 e KAMA Cloud (18 dicembre 2026)

Il test è riproducibile con `python scripts/screen_kama_candidates.py` dopo aver scaricato i report e le serie prezzi del run baseline. Il modulo è coperto da test automatici di causalità.



Screening offline su 34 ETF: le varianti KAMA5 slope e KAMA Cloud gap, anche con shrinkage 50%, non hanno battuto il benchmark a rendimento zero. Non sono state integrate. [Rapporto](docs/KAMA5_CLOUD_SCREEN_2026-12-18.md).

## Screening rolling drift (18 dicembre 2026)

È stato provato offline uno screening di medie mobili dei rendimenti con finestre 20/40/60/120/252 e shrinkage 0,25/0,50/1,00. Il miglior settaggio ha migliorato il benchmark zero di appena 1,4/2,5 punti base su 10/20 sedute sul campione storico già esaminato. Non è stato integrato. [Risultati](docs/ROLLING_DRIFT_SCREEN_2026-12-18.md).

## Candidato ETS (18 dicembre 2026)

Aggiunto `ets_damped_10d` e `ets_damped_20d`: modello ETS(A,Ad,N) a trend additivo smorzato, con parametri fissi alpha=0,20, beta=0,05 e damping=0,98. I rendimenti log giornalieri vengono aggiornati in modo ricorsivo; la previsione è la somma delle proiezioni giornaliere future. La procedura è causale e leggera, ma non replica esattamente Excel FORECAST.ETS (che seleziona automaticamente componenti/stagionalità). Va confrontata con zero, historical mean, Momentum, KAMA, Donchian e Ridge sulle medesime origini. Non promuovere prima di almeno 100 origini maturate per orizzonte e delle verifiche inferenziali previste.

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


## Valutazione prospettica automatica

Il registro append-only conserva la prima previsione per ETF/data/orizzonte/modello/versione. A ogni run, il valutatore cerca i target maturati sulle serie Yahoo Finance con prezzi adjusted coerenti, richiede esattamente 10/20 barre future e scarta finestre con gap calendario superiori a 7 giorni o salti giornalieri almeno del 50%. Le valutazioni sono archiviate separatamente in `archive/forecast_evaluations.csv`; le metriche descrittive per ETF sono in `reports/prospective_oos_metrics.csv`. La maturazione automatica non equivale a validazione: restano necessari almeno 100 origini maturate per modello/orizzonte, inferenza panel/HAC e correzione multiple testing.
