# Stato del progetto

Aggiornamento 18 dicembre 2026: baseline #84, quality #101 e Pages #98 completati con successo sul commit `9506166f`. È stato aggiunto lo screening riproducibile KAMA5/KAMA Cloud (`src/predictorchatgpt/kama_screen.py`, `scripts/screen_kama_candidates.py`) con test di causalità. Screening su 34 ETF: le varianti di previsione hanno MAE peggiore dello zero; il filtro direzionale mostra un vantaggio lieve sul campione completo ma non nella parte recente. [Rapporto KAMA](KAMA5_CLOUD_SCREEN_2026-12-18.md). ETS e rolling drift restano esperimenti non promossi.


Aggiornato il 17 dicembre 2026.

- Repository autonomo: tutta la ricerca sui predictor resta in PREDICTORCHATGPT; nessuna integrazione operativa in BIGCHATGPT o altri repository.
- Universo iniziale: 38 ETF / 38 ISIN distinti. Restano da verificare ticker, venue, copertura e corporate action.
- Perimetro: esclusivamente **10 e 20 sedute future**.
- Ultimo workflow baseline #84 completato con successo sul commit `9506166f`; quality #101 e Pages #98 completati con successo. Artifact: `predictor-baseline-10-20-50288371001`.
- Copertura run #48: 38 serie scaricate; SPEQ.MI bloccato per anomalia di prezzo, XDEQ.MI e NDIA.MI bloccati per gap gravi, VHYA.MI sotto la soglia minima di storico. Le altre serie sono passate o conservate con warning di gap ordinari.
- I gap ordinari >7 giorni restano warning e non sono trattati come rendimenti giornalieri.
- **Nessun predictor è validato e nessun BUY/SELL viene prodotto.**

## Risultati baseline, Ridge, ETS e KAMA

Screening KAMA5/KAMA Cloud sul run #80: 34 ETF, 79.036 origini a 10d e 78.696 a 20d. Migliore variante KAMA Cloud con shrinkage 0,50: MAE medio per ETF 2,779%/3,946% contro zero 2,669%/3,700%; skill -4,11%/-6,63%. Nessuna variante promossa. Il dettaglio, inclusa una verifica descrittiva sulle date più recenti, è in [KAMA5_CLOUD_SCREEN_2026-12-18.md](KAMA5_CLOUD_SCREEN_2026-12-18.md).



Screening rolling drift: finestra 252 e shrinkage 0,50 hanno dato MAE 2,6478%/3,7320% contro zero 2,6618%/3,7573%. Il vantaggio (1,4/2,5 pb) è troppo piccolo e ottenuto sul campione storico già esaminato; candidato non integrato. [Nota metodologica e risultati](ROLLING_DRIFT_SCREEN_2026-12-18.md).



Run #77: 38 serie scaricate; il report contiene 542 righe ETF/modello/orizzonte e il walk-forward 1.256.950 osservazioni modello-target. ETS è presente per entrambi gli orizzonti (68 righe ETF/orizzonte). Media semplice delle metriche per ETF: ETS MAE 4,18% a 10 sedute contro 2,67% dello zero (skill medio per ETF -57,36%); a 20 sedute 7,21% contro 3,70% (skill -100,07%). Balanced accuracy media 46,70%/47,06%, correlazione media -0,066/-0,083. È quindi un candidato respinto sullo storico esplorativo: non va usato come predictor né promosso. Il risultato è descrittivo e non sostituisce il holdout prospettico.



- Run #39: 34 ETF eleggibili. Historical mean skill MAE +1,28% a 10 sedute e +1,77% a 20, ma balanced accuracy 50,48%/50,71% e correlazione -0,011/-0,020: non è un predictor direzionale.
- Momentum 20/60, KAMA slope e Donchian 20 peggiorano il MAE aggregato rispetto allo zero.
- Ridge walk-forward run #46: skill MAE -7,80% a 10 sedute e -10,77% a 20; non promosso.
- Run #48 conferma il quadro. Nel confronto paired sulle stesse date, Ridge e Momentum 60 peggiorano significativamente l'errore assoluto rispetto allo zero; la historical mean non mostra un miglioramento statisticamente distinguibile da zero.
- Inferenza esplorativa HAC e moving-block bootstrap: [report paired run #48](PAIRED_INFERENCE_RUN48_2026-12-17.md). Il report esplicita limiti panel, sovrapposizione dei target, selezione sul campione e assenza di correzione multiple testing. Non è un holdout intatto né una validazione finale.

## Registro prospettico e holdout

- Aggiunto un registro append-only in `archive/forecast_ledger.csv`: conserva la prima previsione all'ultima origine disponibile per ogni ticker/data/orizzonte/modello. Le righe includono fingerprint SHA-256 del motore, commit, run ID e timestamp UTC.\n- Il workflow baseline ha ora permesso `contents: write` e tenta di committare il registro dopo ogni esecuzione; il path `archive/` non attiva un nuovo run baseline. Una copia viene inclusa nell'artifact.\n- Test unitari dedicati verificano che una previsione già archiviata non venga sovrascritta e che origini diverse siano conservate.\n- Protocollo preregistrato in [PROSPECTIVE_HOLDOUT_PROTOCOL.md](PROSPECTIVE_HOLDOUT_PROTOCOL.md): durata minima fino al 30/06/2027 e almeno 100 origini maturate per modello/orizzonte.\n- **Il holdout prospettico è stato avviato: baseline #59 è terminata con successo e il commit automatico `ab9d37b` ha archiviato 474 previsioni, con prima data origine 17/12/2026. Le prime previsioni non sono ancora maturate: serviranno 10/20 nuove sedute per i rispettivi target. Il processo automatico di maturazione dei target e report out-of-sample è implementato; al run #84 non risultavano ancora target prospettici maturati.\n\n
## Esperimenti prospettici direzionali aggiunti il 18 dicembre 2026

- **KAMA regime:** regola congelata KAMA(ER=5) sopra/sotto KAMA(ER=10) e pendenza coerente a 5 sedute. Il primo run ha calcolato 36 righe ETF/orizzonte (18 strumenti × 2), ma il push automatico del registro è stato respinto per una corsa concorrente sul branch. Il workflow ora esegue `git pull --rebase origin main` prima del push. Il nuovo run deve confermare la persistenza del registro.
- **OHLC adjusted:** il download baseline conserva Open/High/Low/Close/Volume da Yahoo Finance con `auto_adjust=True`; le serie bloccate dal controllo qualità sono escluse dagli esperimenti direzionali.
- **Heikin Ashi + Tillson T3:** aggiunti calcolo HA ricorsivo, T3 lunghezza 5 / volume factor 0,70 e filtro direzionale con pendenza a 5 sedute. Segnali e valutazioni sono separati nei file `archive/ha_t3_regime_ledger.csv` e `archive/ha_t3_regime_evaluations.csv`. Non è una replica di codice proprietario TradingView.
- I due filtri direzionali non sono predictor quantitativi di rendimento e non generano BUY/SELL. Protocolli: [KAMA regime](KAMA_REGIME_PROSPECTIVE_PROTOCOL.md) e [HA-T3](HA_T3_PROSPECTIVE_PROTOCOL.md).
- Workflow sul commit `ae666f64`: baseline #105 e quality #? ancora in coda al momento dell'aggiornamento; Pages pubblicazione separata. Il precedente run baseline aveva test, audit dati e calcolo KAMA completati, ma push fallito per non-fast-forward. Nessuna valutazione prospettica era ancora maturata.

## Qualità dati

- SPEQ.MI: salti di prezzo anomali; bloccato, nessuna correzione automatica.
- XDEQ.MI: gap storico grave; verificare la venue alternativa XDEQ.DE prima di qualsiasi uso.
- NDIA.MI: gap pluriennale; sospeso.
- VHYA.MI: storico insufficiente.
- I ticker con warning di gap ordinari restano identificati separatamente dai casi bloccati.

## Prossimi gate

1. Verifica tecnica di ticker/venue, corporate action e serie bloccate.
2. Congelare un holdout cronologico finale che non venga usato per tuning o scelta dei modelli.
3. Definire split temporali con embargo, inferenza panel con clustering temporale e cross-section, bootstrap a blocchi e correzione multiple testing.
4. Solo dopo, valutare separatamente KAMAL5, KAMA Cloud, Heikin Ashi + T3 (con OHLC reali), PMA e NLMS (con specifiche/codice originale), Chronos-3 e TimesFM 2.5.
5. Previsioni probabilistiche e intervalli soltanto dopo aver misurato calibrazione e copertura contro benchmark semplici.

Nessun modello sarà promosso sulla base di ottimizzazioni sul campione già esaminato.


## Pipeline di valutazione prospettica

Implementati `src/predictorchatgpt/evaluation.py` e i relativi test. Ogni esecuzione legge il registro immutabile e le serie adjusted correnti; un target viene registrato soltanto quando sono disponibili esattamente h barre successive (h=10/20), la data origine è presente univocamente e la finestra non presenta gap calendario >7 giorni o salti giornalieri >=50%. I risultati sono append-only in `archive/forecast_evaluations.csv`; le metriche MAE, RMSE, skill vs zero, balanced accuracy, copertura e correlazione vengono rigenerate in `reports/prospective_oos_metrics.csv`. Il fingerprint del motore fa parte della chiave del registro, quindi una nuova versione non sovrascrive quella precedente. Il rapporto resta descrittivo: non calcola ancora inferenza panel/HAC né correzione Holm. I prezzi adjusted del provider possono essere ricalibrati retroattivamente per corporate action; il rapporto conserva il rapporto tra prezzo adjusted corrente all'origine e close salvato nel ledger come diagnostica, senza usarlo per alterare la previsione.
