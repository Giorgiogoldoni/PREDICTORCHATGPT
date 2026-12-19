# Screening combinazione KAMA + Heikin Ashi/T3

Data audit: 19 dicembre 2026  
Fonte prezzi: artifact ETF baseline run `50458665448`, aggiornato al 17 dicembre 2026.  
Script riproducibile: `scripts/screen_regime_combination.py`.

## Definizione del test

Universo: 34 ETF con stato `downloaded` o `downloaded_with_gaps` e almeno 252 barre nel report di copertura. Sono esclusi gli strumenti bloccati per anomalie/gap gravi e quello con storico insufficiente.

- KAMA: bullish se KAMA(ER=5) > KAMA(ER=10) e KAMA(ER=5) > KAMA(ER=5) di cinque barre prima; bearish per le disuguaglianze inverse.
- HA-T3: bullish se HA close > Tillson T3(5, 0,70) e T3 è sopra il valore di cinque barre prima; bearish per le disuguaglianze inverse.
- Combinazione: produce +1 o -1 soltanto quando KAMA e HA-T3 concordano; altrimenti neutral (0).
- Esito: segno del log-rendimento tra origine e la chiusura dopo 10 o 20 barre valide. Sono esclusi percorsi con gap calendario >7 giorni, variazioni giornaliere assolute >=50% e rendimento finale esattamente nullo.

Tutte le formule sono causali: ogni stato usa soltanto dati disponibili all'origine. Gli esiti sovrapposti sono mantenuti per descrivere la frequenza operativa, ma non sono osservazioni indipendenti.

## Risultati — campione completo

| Orizzonte | Modello | Origini | Copertura | Accuratezza sui segnali attivi | Balanced accuracy attiva |
|---|---:|---:|---:|---:|---:|
| 10 | KAMA | 85.457 | 77,31% | 50,13% | 47,76% |
| 10 | HA-T3 | 85.457 | 61,49% | 50,57% | 48,10% |
| 10 | Accordo KAMA + HA-T3 | 85.457 | 47,46% | 50,29% | 47,37% |
| 20 | KAMA | 85.088 | 77,19% | 51,02% | 48,36% |
| 20 | HA-T3 | 85.088 | 61,47% | 51,13% | 48,18% |
| 20 | Accordo KAMA + HA-T3 | 85.088 | 47,34% | 51,38% | 48,03% |

## Controllo cronologico — ultimo 20% delle origini per ETF

| Orizzonte | Modello | Origini | Copertura | Accuratezza sui segnali attivi | Balanced accuracy attiva |
|---|---:|---:|---:|---:|---:|
| 10 | KAMA | 17.105 | 76,88% | 49,89% | 47,37% |
| 10 | HA-T3 | 17.105 | 61,29% | 49,45% | 46,87% |
| 10 | Accordo KAMA + HA-T3 | 17.105 | 47,38% | 50,04% | 46,82% |
| 20 | KAMA | 17.031 | 76,88% | 50,49% | 47,12% |
| 20 | HA-T3 | 17.031 | 61,19% | 51,59% | 47,77% |
| 20 | Accordo KAMA + HA-T3 | 17.031 | 47,25% | 51,62% | 47,20% |

## Interpretazione

La regola di accordo non migliora in modo convincente i due filtri singoli. Riduce la copertura da circa 61–77% a circa 47%, senza aumentare la balanced accuracy. Nel periodo cronologicamente più recente la combinazione resta sostanzialmente allineata ai singoli filtri, non li supera in modo stabile.

La balanced accuracy attiva è calcolata sui soli segnali non neutrali, coerentemente con il valutatore prospettico corrente; perciò va sempre letta insieme alla copertura. Lo script salva anche la balanced accuracy sull'intero campione, dove i neutrali contano come mancata classificazione.

Questa è una ricognizione storica descrittiva, non un test prospettico intatto: gli orizzonti si sovrappongono, i ticker sono correlati e non è stata applicata inferenza HAC/panel né correzione per test multipli. Non dimostra un vantaggio predittivo e non autorizza segnali operativi.

## Correzione di copertura individuata

L'audit del runner ha individuato un difetto concreto: i due script prospettici cercavano i file prezzi e archiviavano i segnali usando il ticker corto del registro (es. `MWEQ`), mentre i file e il report di copertura usano il simbolo Yahoo risolto (es. `MWEQ.MI`). Il confronto con l'insieme di simboli eleggibili escludeva quindi ETF validi quando i due codici non coincidevano.

I runner KAMA e HA-T3 ora usano `resolve_yahoo_symbol(ticker, listing_venue)` sia per il controllo di eleggibilità sia per il percorso del file e il ticker archiviato. È stato aggiunto un test unitario per Borsa Italiana, Xetra, Euronext Paris e ticker già suffissati.

Le righe storiche già archiviate non vengono riscritte. Il successivo workflow aggiungerà le nuove osservazioni mancanti con simbolo Yahoo coerente. La correzione di copertura è separata dai risultati dello screening e non cambia le regole dei due indicatori.
