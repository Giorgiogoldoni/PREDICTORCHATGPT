# Screening KAMA, HA-T3 e ipotesi contrarian

Data elaborazione: 19 dicembre 2026  
Dati OHLC adjusted: artifact ETF baseline run `50466062981`, con prezzi fino al 17 dicembre 2026.  
Universo: 34 ETF eleggibili (24 senza gap warning, 10 con gap ordinari), esclusi 3 in revisione qualità e 1 con storico insufficiente.  
Script: `scripts/screen_regime_combination.py`. Risultati completi: `reports/regime_combination_screen.csv`.

## Regole testate

- KAMA trend: bullish se KAMA(ER=5) > KAMA(ER=10) e KAMA5 > KAMA5 cinque barre prima; bearish per le disuguaglianze inverse.
- HA-T3 trend: bullish se HA close > Tillson T3(5, 0,70) e T3 > T3 cinque barre prima; bearish per le disuguaglianze inverse.
- Accordo: segnale soltanto quando KAMA e HA-T3 concordano; altrimenti neutral.
- Contrarian: inverte il segnale trend; per la combinazione inverte soltanto l'accordo non neutrale. Disaccordo e neutralità restano flat.
- Target: segno del log-rendimento da origine a close dopo 10 o 20 barre. Esclusi percorsi con gap calendario >7 giorni, variazione giornaliera assoluta >=50% e target esattamente nullo.

Tutte le caratteristiche sono calcolate alla data di origine, senza usare il futuro. Sono state valutate 85.457 origini ETF per 10 sedute e 85.088 per 20 sedute (170.545 righe complessive). Le osservazioni sono sovrapposte e cross-correlate.

## Ultimo 20% cronologico per ETF

Balanced accuracy sui soli segnali attivi; copertura indicata separatamente.

| Orizzonte | Modello | Copertura | Accuratezza attiva | Balanced accuracy |
|---|---|---:|---:|---:|
| 10 | KAMA trend | 76,88% | 49,89% | 47,37% |
| 10 | HA-T3 trend | 61,29% | 49,45% | 46,87% |
| 10 | Accordo trend | 47,38% | 50,04% | 46,82% |
| 10 | KAMA contrarian | 76,88% | 50,11% | 52,63% |
| 10 | HA-T3 contrarian | 61,29% | 50,55% | 53,13% |
| 10 | Accordo contrarian | 47,38% | 49,96% | 53,18% |
| 20 | KAMA trend | 76,88% | 50,49% | 47,12% |
| 20 | HA-T3 trend | 61,19% | 51,59% | 47,77% |
| 20 | Accordo trend | 47,25% | 51,62% | 47,20% |
| 20 | KAMA contrarian | 76,88% | 49,51% | 52,88% |
| 20 | HA-T3 contrarian | 61,19% | 48,41% | 52,23% |
| 20 | Accordo contrarian | 47,25% | 48,38% | 52,80% |

## Lettura

Il filtro trend non mostra una balanced accuracy superiore al 50% in questo controllo cronologico. La semplice inversione dei segnali produce invece balanced accuracy fra 52,23% e 53,18% nell'ultimo 20% delle origini, sia per i filtri singoli sia per l'accordo.

È un indizio da verificare, non una scoperta validata. La balanced accuracy attiva misura il bilanciamento fra sensibilità rialzista e ribassista; non equivale a rendimento, precisione dei singoli segnali, né accuratezza economica dopo costi. Nell'ultimo periodo, la directional accuracy dell'accordo contrarian è 49,96% a 10 sedute e 48,38% a 20 sedute: il dato non autorizza a definirlo un predictor affidabile.

L'inversione è stata individuata dopo aver esaminato lo stesso campione storico. Non è quindi un holdout indipendente; le origini si sovrappongono, i ticker sono correlati, non è stata applicata inferenza panel/HAC o correzione per test multipli. Non si può escludere un effetto di selezione post-hoc.

## Decisione sperimentale

Ho congelato una nuova ipotesi prospettica, separata dai modelli KAMA e HA-T3 esistenti:

- modello: `kama_ha_contrarian_agreement`;
- se KAMA e HA-T3 concordano bullish, registra bearish;
- se concordano bearish, registra bullish;
- se sono discordi o neutrali, registra neutral;
- orizzonti separati: 10 e 20 sedute;
- fingerprint e ledger dedicati, senza sovrascrivere le serie precedenti.

Il nuovo modello viene registrato e valutato in modo prospettico tramite il workflow ETF baseline. La versione resta sperimentale e non entra nei segnali operativi finché non raggiunge il campione prospettico stabilito dal protocollo generale (almeno 100 origini maturate per orizzonte e osservazione almeno fino al 30/06/2027).
