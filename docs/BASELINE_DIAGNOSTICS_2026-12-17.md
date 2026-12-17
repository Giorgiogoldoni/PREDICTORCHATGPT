# Diagnostica estesa baseline — 17 dicembre 2026

## Dataset effettivamente analizzato

Artifact del workflow **ETF baseline 10-20 sessions #39**, commit `a71eff6094072c49da7e4d017b89c140af7fa39c`, esito success. Dati aggiornati al 17/12/2026.

- 38 ETF/ISIN nel registro.
- 34 ETF eleggibili nelle metriche; 4 esclusi dal gate qualità/storico.
- 945.984 righe previsionali, 34 ETF, 6 modelli (incluso zero), due orizzonti.
- Target maturati: 79.002 osservazioni per modello a 10 sedute e 78.662 a 20 sedute.

## Qualità dati

| Stato | Numero | Nota |
|---|---:|---|
| Scaricati senza flag | 24 | Ammessi |
| Gap ordinari | 10 | Warning, ammessi |
| Anomalia prezzo/gap grave | 3 | Esclusi |
| Storico insufficiente | 1 | Escluso |

Serie da verificare:
- SPEQ.MI: salti provider 49,32 -> 4.928,50 -> 49,40 nell'aprile 2025.
- XDEQ.MI: 18 gap >7 giorni, incluso un gap di 133 giorni nel 2016. Non significa che l'ETF non sia negoziabile: la serie Yahoo scelta per la venue Milan va confrontata con XDEQ.DE (stesso ISIN/listing alternativo) prima di decidere l'esclusione definitiva.
- NDIA.MI: un gap di 2.530 giorni; il simbolo o la serie richiedono verifica.
- VHYA.MI: 207 barre, sotto la soglia di 253.

I gap ordinari non sono stati trasformati in rendimenti giornalieri e non sono stati corretti automaticamente.

## Risultati aggregati pooled

MAE e zero-MAE sono rendimenti logaritmici assoluti. Skill = 1 - MAE modello / MAE previsione zero. Metriche direzionali calcolate separatamente.

| Orizzonte | Modello | MAE | Zero MAE | Skill | Accuracy | Balanced accuracy | Correlazione |
|---|---|---:|---:|---:|---:|---:|---:|
| 10 | Zero | 2,66% | 2,66% | 0,00% | n.a. | n.a. | n.a. |
| 10 | Media storica | 2,63% | 2,66% | +1,28% | 57,71% | 50,48% | -0,011 |
| 10 | Momentum 60 | 2,89% | 2,66% | -8,50% | 51,04% | 47,63% | -0,097 |
| 10 | Momentum 20 | 3,29% | 2,66% | -23,62% | 49,94% | 47,74% | -0,045 |
| 10 | KAMA slope | 3,33% | 2,66% | -25,14% | 50,57% | 48,39% | -0,018 |
| 10 | Donchian 20 | 3,54% | 2,66% | -32,87% | 50,40% | 47,82% | -0,031 |
| 20 | Zero | 3,76% | 3,76% | 0,00% | n.a. | n.a. | n.a. |
| 20 | Media storica | 3,69% | 3,76% | +1,77% | 59,10% | 50,71% | -0,020 |
| 20 | Momentum 60 | 4,31% | 3,76% | -14,70% | 52,55% | 48,48% | -0,124 |
| 20 | Donchian 20 | 4,93% | 3,76% | -31,19% | 51,17% | 48,04% | -0,054 |
| 20 | Momentum 20 | 5,33% | 3,76% | -41,98% | 50,57% | 47,87% | -0,077 |
| 20 | KAMA slope | 5,43% | 3,76% | -44,67% | 51,07% | 48,33% | -0,061 |

La media storica prevede positivo nell'88,2% circa delle osservazioni. La sua accuracy 57,7%-59,1% è quindi largamente influenzata dal drift positivo del mercato; balanced accuracy appena sopra 50% e correlazione quasi nulla/negativa non dimostrano capacità predittiva utile.

## Controllo non sovrapposto

Ho ricampionato tutte le possibili fasi di partenza, prendendo una previsione ogni 10 o 20 sedute per ETF e mediando i risultati tra le fasi.

| Orizzonte | Modello | MAE | Skill vs zero | Accuracy | Balanced accuracy | Correlazione |
|---|---|---:|---:|---:|---:|---:|
| 10 | Media storica | 2,63% | +1,28% | 57,71% | 50,48% | -0,011 |
| 10 | Momentum 60 | 2,89% | -8,50% | 51,04% | 47,63% | -0,097 |
| 20 | Media storica | 3,69% | +1,77% | 59,10% | 50,71% | -0,020 |
| 20 | Momentum 60 | 4,31% | -14,70% | 52,55% | 48,48% | -0,123 |

Le diverse fasi sono campioni non sovrapposti, ma la loro media riproduce quasi esattamente il risultato pooled perché, considerate insieme, ricoprono tutte le date. Non è quindi una correzione inferenziale della dipendenza seriale. La variabilità tra fasi della media storica è contenuta: balanced accuracy 50,18%-50,87% a 10 sedute e 50,24%-51,24% a 20; la correlazione resta negativa in tutte le fasi. Il controllo è soltanto una diagnostica di sensibilità alla fase di campionamento, non sostituisce HAC, bootstrap a blocchi o holdout intatto.

## Stabilità recente: previsioni con data dal 1 gennaio 2025

| Orizzonte | Modello | MAE | Skill vs zero | Accuracy | Balanced accuracy | Correlazione |
|---|---|---:|---:|---:|---:|---:|
| 10 | Media storica | 2,79% | +1,65% | 59,72% | 50,18% | -0,049 |
| 10 | Momentum 60 | 3,05% | -7,34% | 53,28% | 48,23% | -0,089 |
| 10 | KAMA slope | 3,36% | -18,47% | 53,68% | 50,86% | +0,023 |
| 20 | Media storica | 3,93% | +2,90% | 62,88% | 50,62% | -0,072 |
| 20 | Momentum 60 | 4,49% | -10,92% | 57,77% | 51,22% | -0,100 |
| 20 | KAMA slope | 5,37% | -32,84% | 53,46% | 49,43% | +0,026 |

La lettura recente è coerente con quella complessiva: la media storica resta un benchmark di drift, non un predictor robusto. Alcuni indicatori hanno balanced accuracy leggermente superiore al 50% in finestre recenti, ma il MAE peggiora e la correlazione resta debole; non basta per promuoverli.

## Risultati per ETF

- La media storica ha MAE migliore dello zero in 29 ETF su 34, ma balanced accuracy >50% in un solo ETF a ciascun orizzonte. È il tipico effetto di una previsione di drift, non di timing.
- Momentum 20 e Donchian 20 non battono la baseline zero per MAE in nessuno dei 34 ETF, a entrambi gli orizzonti.
- Momentum 60 non batte la baseline zero per MAE in nessun ETF.
- KAMA slope batte la baseline zero per MAE soltanto in un ETF a 10 sedute e in nessuno a 20.
- L'unico risultato di balanced accuracy molto alto (WELE.MI, KAMA slope, n=15 a 10 sedute) ha campione troppo piccolo e non va interpretato come evidenza.

## Audit metodologico del motore

Verifiche positive:
- Le feature sono calcolate usando dati non successivi alla data della previsione.
- I target sono rendimenti logaritmici tra close alla data di previsione e close dopo 10/20 osservazioni valide.
- I target non maturati sono esclusi.
- Il canale Donchian usa i 20 close precedenti, senza includere il close corrente nei limiti.
- La KAMA è ricorsiva e causale.
- I test automatici passano nel workflow #39.

Limiti che restano:
1. Non è ancora un holdout finale intatto e congelato; il walk-forward corrente è una valutazione esplorativa sull'intera storia.
2. Mancano errori standard HAC/cluster e bootstrap a blocchi per la dipendenza seriale e cross-ETF.
3. Mancano correzione multiple testing e intervalli di confidenza per la selezione fra modelli/ETF.
4. Le categorie sono eterogenee e alcune hanno pochi ETF; l'aggregazione non deve essere interpretata come un portafoglio.
5. Le serie ETF e i prezzi adjusted richiedono verifica di corporate action, venue e valuta.
6. Il controllo di gap di calendario non verifica ancora ogni seduta attesa per ciascun mercato; XDEQ.MI mostra perché serve il confronto tra listing alternativi.

## Decisioni e prossime analisi

- Non promuovere nessun modello e non produrre segnali BUY/SELL.
- Conservare la media storica come benchmark di drift, non come predictor.
- Esaminare XDEQ.DE in alternativa a XDEQ.MI e risolvere NDIA.MI.
- Verificare corporate action e qualità del prezzo di tutti i listing.
- Aggiungere metriche probabilistiche e modelli di direzione con soglia neutrale, oltre al semplice segno della previsione.
- Implementare test HAC/bootstrap e holdout cronologico intatto.
- Solo dopo, confrontare KAMA5, KAMA Cloud, Heikin Ashi, PMA e NLMS sullo stesso campione e con identico protocollo.

**Conclusione:** la pipeline è funzionante, ma i risultati del 17/12/2026 non mostrano un vantaggio predittivo robusto a 10 o 20 sedute. Il prossimo progresso deve essere metodologico e sui dati, non l'aggiunta indiscriminata di indicatori.
