# Inferenza esplorativa paired vs zero — run #48 (17 dicembre 2026)

## Scopo e perimetro

Analisi aggiuntiva dell'artifact del workflow ETF baseline #48 (run ID `50118299370`, commit `3943db10dcc39dad40ee9b88e52c9c9cff44435c`). Confronta gli errori assoluti dei modelli con il forecast zero sulle stesse osservazioni disponibili per ciascun modello.

Per ogni data e orizzonte si calcola prima la differenza di perdita per ciascun ETF:

`improvement = |actual| - |prediction - actual|`

Valori positivi favoriscono il modello; valori negativi favoriscono il benchmark zero. Le differenze vengono poi mediate trasversalmente tra gli ETF per ciascuna data. L'inferenza è eseguita sulla serie temporale delle medie giornaliere, con Newey-West/HAC (lag pari a h-1) e moving-block bootstrap non circolare (lunghezza blocco pari all'orizzonte; 4.000 repliche, seed 42).

## Risultati

Le grandezze sono rendimenti logaritmici: 0,001 equivale approssimativamente a 0,10 punti percentuali.

| Orizzonte | Modello | Date | Miglioramento medio vs zero | IC 95% HAC | p HAC | IC 95% block bootstrap |
|---|---:|---:|---:|---:|---:|---:|
| 10 sedute | Historical mean | 4.576 | -0,0024% | [-0,0371%; +0,0324%] | 0,893 | [-0,0390%; +0,0293%] |
| 10 sedute | Ridge ML | 4.507 | -0,2736% | [-0,3505%; -0,1968%] | <0,001 | [-0,3465%; -0,1934%] |
| 10 sedute | Momentum 60 | 4.576 | -0,2380% | [-0,3087%; -0,1672%] | <0,001 | [-0,3111%; -0,1681%] |
| 20 sedute | Historical mean | 4.566 | -0,0237% | [-0,1215%; +0,0741%] | 0,635 | [-0,1256%; +0,0666%] |
| 20 sedute | Ridge ML | 4.487 | -0,5298% | [-0,7179%; -0,3417%] | <0,001 | [-0,6625%; -0,3347%] |
| 20 sedute | Momentum 60 | 4.566 | -0,6092% | [-0,7942%; -0,4242%] | <0,001 | [-0,8066%; -0,4374%] |

## Interpretazione

- La historical mean non mostra un vantaggio statisticamente distinguibile dal benchmark zero in questa analisi paired: gli intervalli includono zero a entrambi gli orizzonti.
- Ridge ML e Momentum 60 risultano peggiori del benchmark zero; gli intervalli HAC e bootstrap sono interamente negativi.
- Questo rafforza la decisione di non promuovere Ridge né Momentum 60 come predictor operativo.
- Il risultato non autorizza BUY/SELL e non dimostra che il benchmark zero sia un modello predittivo: indica soltanto che i candidati testati non hanno ridotto l'errore assoluto in modo robusto.

## Limiti inferenziali

Questa è una diagnostica esplorativa, non una validazione finale:
1. La media cross-section per data non modella esplicitamente la dipendenza residua tra ETF.
2. Le finestre target si sovrappongono; HAC e blocchi di lunghezza h attenuano la dipendenza temporale ma non la eliminano né sostituiscono un disegno con embargo.
3. Il campione è stato già usato per selezionare e diagnosticare i modelli: non è un holdout intatto.
4. Non è applicata una correzione per multiple testing.
5. Le serie con flag qualità restano soggette alle regole di esclusione/warning dell'audit originario.

## Decisioni e prossimi gate

- Ridge ML: mantenere solo come esperimento respinto.
- Historical mean: benchmark descrittivo, non predictor validato.
- Momentum 60: non promuovere.
- Prima di ogni nuovo modello: fissare un holdout cronologico intatto, definire a priori metriche e universo, usare split temporali con embargo, inferenza panel con clustering temporale e cross-section, e correzione multiple testing.
- Nessun segnale operativo finché un modello non supera i benchmark nel protocollo preregistrato.

Fonte dati: artifact `predictor-baseline-10-20-50118299370` del run #48. Analisi riproducibile a partire da `reports/walkforward_predictions.csv`.
