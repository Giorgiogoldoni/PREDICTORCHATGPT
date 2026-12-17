# Primo test del modello Ridge walk-forward — 17 dicembre 2026

## Esito sintetico

Il nuovo modello supervisionato Ridge è stato eseguito correttamente nel workflow baseline run #46. Test automatici, audit dati, walk-forward e upload artifact sono terminati con successo.

**Esito quantitativo: Ridge NON supera il benchmark a previsione zero. Non va usato per segnali né per decisioni operative.**

Artifact: `predictor-baseline-10-20-50115685116` (run #46). Dataset aggiornato al 17/12/2026. Le metriche aggregate sotto sono calcolate sulle osservazioni disponibili per ciascun modello; per Ridge è riportato anche il confronto sul medesimo sottoinsieme di date della previsione zero.

## Risultati aggregati

MAE e RMSE sono espressi in rendimento logaritmico.

| Orizzonte | Modello | N | MAE | MAE skill vs zero | Balanced accuracy | Correlazione |
|---|---:|---:|---:|---:|---:|---:|
| 10 sedute | Zero | 79.002 | 2,66% | 0,00% | — | — |
| 10 sedute | Media storica | 79.002 | 2,63% | +1,28% | 50,48% | -0,011 |
| 10 sedute | Ridge ML | 76.710 | 2,86% | -7,80% | 48,60% | -0,074 |
| 20 sedute | Zero | 78.662 | 3,76% | 0,00% | — | — |
| 20 sedute | Media storica | 78.662 | 3,69% | +1,77% | 50,71% | -0,020 |
| 20 sedute | Ridge ML | 76.050 | 4,15% | -10,77% | 49,19% | +0,035 |

### Confronto a parità di osservazioni

Sul sottoinsieme esatto di date in cui Ridge produce una previsione, il benchmark zero ha MAE 2,658% a 10 sedute contro 2,865% di Ridge; a 20 sedute 3,744% contro 4,148%.

Ridge ha MAE inferiore alla previsione zero soltanto in 0 ETF su 33 a 10 sedute e in 2 ETF su 33 a 20 sedute. Non emerge un vantaggio replicabile.

## Periodo recente dal 2025-01-01

| Orizzonte | Modello | N | MAE | Skill vs zero | Correlazione |
|---|---|---:|---:|---:|---:|
| 10 sedute | Zero | 15.456 | 2,84% | 0,00% | — |
| 10 sedute | Media storica | 15.456 | 2,79% | +1,65% | -0,049 |
| 10 sedute | Ridge ML | 15.234 | 3,09% | -8,27% | -0,042 |
| 20 sedute | Zero | 15.116 | 4,05% | 0,00% | — |
| 20 sedute | Media storica | 15.116 | 3,93% | +2,90% | -0,071 |
| 20 sedute | Ridge ML | 14.865 | 4,52% | -10,86% | -0,097 |

## Decisione

1. Ridge resta nel repository come esperimento riproducibile, ma viene **respinto come predictor attuale**.
2. Non ottimizzare alpha o feature sullo stesso periodo di valutazione: produrrebbe selection bias.
3. Il prossimo sviluppo deve concentrarsi su un disegno di validazione temporale più rigoroso e su modelli con ipotesi differenti, non su tuning opportunistico di Ridge.
4. Prima di introdurre nuovi modelli, congelare un holdout finale cronologico e definire una procedura nested walk-forward per la selezione degli iperparametri.
5. Aggiungere bootstrap a blocchi per serie temporali e intervalli di confidenza, con correzione per confronti multipli.
6. Nessun BUY/SELL e nessuna previsione puntuale da presentare come affidabile finché un modello non batte stabilmente i benchmark fuori campione.

## Nota metodologica

Il Ridge è stato stimato separatamente per ogni ETF e orizzonte con input causali (rendimenti 5/10/20/60, volatilità 20/60, pendenza KAMA 10/30 e drawdown 20/60). La standardizzazione usa solo il training set. Alla data di previsione i sono ammesse soltanto etichette con data finale già maturata (j+h <= i). La finestra di training è al massimo 756 osservazioni e il minimo 252 etichette valide.

Il fatto che workflow e test passino certifica la corretta esecuzione del codice, non la capacità predittiva del modello. Le osservazioni a 10/20 sedute si sovrappongono nel tempo: le statistiche aggregate sono descrittive e non sostituiscono HAC/bootstrap a blocchi o un holdout intatto.
