# Audit baseline ETF — 17 dicembre 2026

## Esecuzione verificata

- Workflow: **ETF baseline 10-20 sessions**, run #37.
- GitHub Actions: completato il 17/12/2026 alle 00:06 UTC, esito **success**.
- Test automatici, audit dati, walk-forward e upload artifact: tutti completati.
- Artifact: `predictor-baseline-10-20-49937820181` (conservato da GitHub fino al 16/01/2027).
- Universo: 38 ETF registrati; prezzi disponibili fino al 15/12/2026.

## Qualità dei dati

| Stato | ETF |
|---|---:|
| Scaricati senza flag | 24 |
| Scaricati con gap di calendario (warning) | 10 |
| Bloccati per anomalia di prezzo o gap grave | 3 |
| Storico insufficiente | 1 |
| **Totale** | **38** |

Esclusioni dal calcolo:
- **SPEQ.MI**: due salti giornalieri anomali; non correggere automaticamente.
- **XDEQ.MI**: gap storico grave; da verificare.
- **NDIA.MI**: gap storico pluriennale e storico insufficiente per una valutazione attendibile.
- **VHYA.MI**: 205 prezzi validi, sotto la soglia minima di 253.

I gap ordinari degli altri dieci ETF restano warning e non vengono trasformati in rendimenti giornalieri.

## Risultati aggregati esplorativi

Media semplice tra ETF con almeno 30 target maturati per modello e orizzonte (33 ETF). Rendimenti e MAE sono espressi in percentuale.

| Orizzonte | Modello | MAE | MAE baseline zero | Skill vs zero | Accuratezza direzionale | Balanced accuracy | Correlazione |
|---|---|---:|---:|---:|---:|---:|---:|
| 10 sedute | Zero | 2,67% | 2,67% | 0,00% | n.a. | n.a. | n.a. |
| 10 sedute | Media storica | 2,63% | 2,67% | +1,64% | 58,41% | 49,43% | -0,159 |
| 10 sedute | Momentum 60 | 2,90% | 2,67% | -8,26% | 51,31% | 46,77% | -0,147 |
| 10 sedute | KAMA slope | 3,32% | 2,67% | -24,49% | 50,82% | 48,06% | -0,047 |
| 10 sedute | Momentum 20 | 3,29% | 2,67% | -23,59% | 50,40% | 47,64% | -0,084 |
| 10 sedute | Donchian 20 | 3,55% | 2,67% | -33,53% | 50,79% | 47,69% | -0,066 |
| 20 sedute | Zero | 3,77% | 3,77% | 0,00% | n.a. | n.a. | n.a. |
| 20 sedute | Media storica | 3,68% | 3,77% | +2,95% | 60,52% | 49,25% | -0,220 |
| 20 sedute | Momentum 60 | 4,30% | 3,77% | -13,70% | 53,68% | 47,62% | -0,186 |
| 20 sedute | KAMA slope | 5,39% | 3,77% | -43,48% | 51,41% | 47,64% | -0,095 |
| 20 sedute | Momentum 20 | 5,31% | 3,77% | -41,48% | 50,96% | 47,07% | -0,118 |
| 20 sedute | Donchian 20 | 4,93% | 3,77% | -31,88% | 51,63% | 47,43% | -0,097 |

## Interpretazione

1. **Nessun modello predittivo supera in modo convincente il benchmark zero.** La media storica riduce il MAE solo marginalmente: circa 0,04 punti percentuali, sia a 10 sia a 20 sedute.
2. L'accuratezza direzionale della media storica (58–61%) è ingannevole se letta da sola: la balanced accuracy resta sotto il 50% e la correlazione previsione-rendimento è negativa. Il modello sfrutta soprattutto la prevalenza dei rendimenti positivi, non dimostra di distinguere bene i movimenti.
3. Momentum 20/60, KAMA slope e Donchian 20 peggiorano il MAE rispetto alla previsione zero nell'aggregato.
4. Un ricampionamento su tutte le possibili fasi di partenza a intervalli di 10/20 sedute mostra balanced accuracy della media storica vicina al 50% e correlazione negativa in ogni fase. Attenzione: la media dei risultati delle fasi ricopre tutte le date e non costituisce una correzione inferenziale della dipendenza seriale. Per questo servono ancora HAC/bootstrap a blocchi e holdout intatto; dettagli e intervalli tra fasi in BASELINE_DIAGNOSTICS_2026-12-17.md.

## Decisioni

- **Nessun BUY/SELL e nessuna promozione di modello.**
- Mantenere separati 10 e 20 giorni e i risultati per singolo ETF/categoria.
- Prima di testare KAMAL5, KAMA Cloud, Heikin Ashi, PMA, NLMS o foundation model, completare la validazione della pipeline e il confronto statistico.
- Prossimo gate: verifica ticker/venue e corporate action; embargo e test non sovrapposti/HAC; holdout cronologico intatto; correzione multiple testing; registro immutabile delle previsioni prima della maturazione.

**Conclusione:** la pipeline gira e produce risultati riproducibili, ma al 17/12/2026 non esiste ancora un predictor validato per 10 o 20 sedute.
