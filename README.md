# PREDICTORCHATGPT

## KAMA CLOUD ELASTIC 2.0 — pannello e metodo

**[Apri il pannello aggiornato con la tabella degli ETF e i grafici individuali](https://giorgiogoldoni.github.io/PREDICTORCHATGPT/#kama-cloud-elastic-dashboard)**

**[Leggi il protocollo completo](docs/KAMA_CLOUD_ELASTIC_2_0.md)**  
**[Registro prezzi di entrata e uscita](docs/KAMA_CLOUD_TRADE_LEDGER.md)**

Il pannello riporta per ogni ETF eleggibile: regime della nuvola (verde/rossa/neutra), fase di restringimento, larghezza e variazione, pendenza, velocità, tranche teoriche e grafico prezzo + nuvola KAMA. I dati sono generati dal workflow dopo il controllo qualità delle serie adjusted. La tranche teorica non è una posizione personale. Le uscite sono ancora sperimentali e non vengono pubblicati segnali operativi BUY/SELL.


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
Ultimo aggiornamento: **18 dicembre 2026**. Screening KAMA5/KAMA Cloud su 34 ETF: le varianti di previsione quantitativa non hanno battuto il benchmark a rendimento zero. Il filtro direzionale ha mostrato un vantaggio lieve sul campione completo, non confermato nel 20% cronologicamente più recente. Nessun modello è validato e il laboratorio non genera BUY/SELL. [Stato dettagliato](docs/PROJECT_STATUS.md).

## Registro prospettico e holdout
Il registro immutabile archivia la prima previsione per ETF/data/orizzonte/modello/versione, con fingerprint del motore e provenienza. Il periodo holdout prospettico richiede un run riuscito e il commit del registro. Protocollo: [holdout prospettico](docs/PROSPECTIVE_HOLDOUT_PROTOCOL.md).

## Screening KAMA5 / KAMA Cloud
Test riproducibile con `python scripts/screen_kama_candidates.py`. Le varianti KAMA5 slope e KAMA Cloud gap, anche con shrinkage 50%, non hanno battuto il benchmark zero. [Rapporto storico](docs/KAMA5_CLOUD_SCREEN_2026-12-18.md).

### Esperimento separato: KAMA Cloud 50/50 a tranche\nLa nuova ipotesi acquista il 50% alla prima contrazione della nuvola rossa e completa al cambio verde; vende il 50% alla prima contrazione della nuvola verde e chiude al cambio rosso. Non ha un orizzonte fisso ed è separata dai modelli esistenti. Specifiche congelate prima del backtest: [protocollo KAMA Cloud 50/50](docs/KAMA_CLOUD_STAGED_50_50_PROTOCOL.md). È un esperimento di ricerca, non un segnale operativo.\n\n### Esperimento prospettico separato: KAMA regime
Il filtro bullish/bearish/neutral viene registrato e valutato separatamente dalle previsioni quantitative, per non confondere uno stato direzionale con un rendimento atteso. Per l'esperimento contrarian KAMA + HA-T3, il registro include ora 5 sedute (orizzonte principale), oltre a 10 e 20 sedute. I file sono `archive/kama_regime_ledger.csv` e `archive/kama_regime_evaluations.csv`; le metriche sono `reports/kama_regime_prospective_metrics.csv`. Regola e criteri di valutazione sono congelati in [protocollo KAMA regime](docs/KAMA_REGIME_PROSPECTIVE_PROTOCOL.md). Nessun uso operativo prima del 30/06/2027 e di almeno 100 origini maturate per orizzonte.

### Esperimento prospettico contrarian KAMA + HA-T3
Il controllo storico suggerisce di testare, senza promuoverla, una regola distinta: invertire il segnale soltanto quando KAMA e HA-T3 concordano in modo non neutrale; disaccordo e neutralità restano flat. Il modello ha identità e archivio prospettico separati. [Protocollo e risultati storici](docs/CONTRARIAN_KAMA_HA_T3_PROTOCOL_2026-12-19.md).

### Confronto storico KAMA + HA-T3
Screen descrittivo della regola di accordo e controllo cronologico, con script riproducibile. L'accordo non ha mostrato un miglioramento convincente rispetto ai filtri singoli e non è promosso. L'audit ha inoltre corretto la risoluzione dei simboli Yahoo nei due runner prospettici. [Risultati e metodologia](docs/KAMA_HA_T3_COMBINATION_SCREEN_2026-12-19.md).

### Esperimento prospettico: Heikin Ashi + Tillson T3
Il download baseline conserva ora OHLCV adjusted (`auto_adjust=True`) e il controllo qualità esclude le serie bloccate. Il filtro sperimentale usa Heikin Ashi, Tillson T3 (lunghezza 5, volume factor 0,70) e pendenza a 5 sedute; archivia bullish/bearish/neutral separatamente su 10 e 20 sedute. Non è un predictor quantitativo e non è un segnale operativo. [Protocollo HA-T3](docs/HA_T3_PROSPECTIVE_PROTOCOL.md).

## Altri candidati non promossi
- Rolling drift: vantaggio storico di appena 1,4/2,5 punti base su 10/20 sedute, non integrato. [Risultati](docs/ROLLING_DRIFT_SCREEN_2026-12-18.md).
- ETS damped: modello ricorsivo sperimentale, non equivalente in ogni dettaglio a Excel FORECAST.ETS; da confrontare ma non promosso.
- Ridge ML: respinto perché peggiora il benchmark zero nel walk-forward storico.
- Heikin Ashi + T3 richiede dati OHLC adjusted; PMA e NLMS richiedono le specifiche/codice originale.

## Struttura
- `data/`: universo e prezzi;
- `src/`: motori;
- `scripts/`: esecuzione e audit;
- `tests/`: test automatici;
- `docs/`: protocollo, universo, registro e stato;
- `reports/`: risultati riproducibili nell'artifact dei workflow;
- `.github/workflows/`: automazioni.

---
Aggiornamento: 2026-12-18.


## Modello sperimentale: KAMA CLOUD ELASTIC 2.0

La variante di riferimento per l'ingresso è `two_25`: 25% al primo restringimento della nuvola rossa, 25% al successivo restringimento in fase rossa e 50 punti percentuali aggiuntivi al cambio verde, sommati alla posizione già raggiunta e con tetto del 100%. L'espansione della nuvola mette in pausa la seconda tranche; se al cambio verde è stata eseguita una sola tranche rossa, la posizione arriva al 75%. Le varianti a una e tre tranche restano benchmark comparativi. Le uscite non sono ancora congelate e non sono promosse. Il workflow baseline esegue già il confronto e pubblica il ledger degli eventi e le metriche come artifact. [Protocollo KAMA CLOUD ELASTIC 2.0](docs/KAMA_CLOUD_ELASTIC_2_0.md).

