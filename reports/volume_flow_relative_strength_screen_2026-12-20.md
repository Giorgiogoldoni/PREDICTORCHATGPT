# Screening rialzista: flussi, volume e forza relativa
Data analisi: 20 dicembre 2026
Fonte dati: archivio OHLCV del workflow baseline 5/10/20 del 20 dicembre 2026.

## Protocollo
- Universo: 33 ETF (34 serie disponibili meno SWDA usato come benchmark); esclusi i ticker bloccati per anomalie/gap gravi e quelli con storia insufficiente. Le serie con warning di gap sono mantenute, quindi il risultato resta esplorativo.
- Segnale calcolato alla chiusura di t; ingresso alla chiusura di t+1; uscita alla chiusura di t+6 (5 sedute di detenzione).
- Periodo recente: ultimo 20% delle osservazioni disponibili per ciascun ETF.
- Per evitare accumulo di segnali quasi identici, cooldown di 5 osservazioni per ETF e regola.
- Benchmark: rendimento medio a 5 sedute dello stesso ETF nel rispettivo periodo recente.
- Extra-rendimento aggregato per evento; intervallo di confidenza bootstrap al 95% della media degli extra-rendimenti per ETF (33 cluster; 10.000 ricampionamenti).

## Regole fissate prima del confronto
1. Forza relativa in accelerazione (RS_accel): rendimento a 5 e 20 sedute dell'ETF entrambi superiori al rendimento corrispondente di SWDA.
2. Flusso Chaikin + forza relativa (CMF_RS): CMF(20) positivo e in aumento rispetto a 5 sedute prima, con forza relativa a 5 sedute positiva.
3. OBV + forza relativa (OBV_RS): somma a 10 sedute dei volumi con segno del rendimento giornaliero positiva, con forza relativa a 5 e 20 sedute positiva.
4. Volume in espansione + forza relativa (VolSurge_RS): volume giornaliero almeno 1,2 volte la mediana a 20 sedute, rendimento giornaliero positivo e forza relativa a 5 sedute positiva.

## Risultati: ultimo 20% delle serie
Rendimenti in percentuale; entrata t+1, uscita t+6.

| Regola | Eventi | ETF | Media segnale | Media benchmark | Extra | Hit rate segnale | Hit rate benchmark | IC 95% extra per ETF |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| RS_accel | 1.120 | 33 | +0,241% | +0,302% | -0,061% | 58,1% | 57,9% | [-0,160%; +0,038%] |
| CMF_RS | 824 | 32 | +0,057% | +0,306% | -0,249% | 54,9% | 57,7% | [-0,583%; -0,159%] |
| OBV_RS | 818 | 33 | +0,196% | +0,310% | -0,114% | 57,9% | 57,9% | [-0,347%; -0,040%] |
| VolSurge_RS | 782 | 33 | +0,275% | +0,299% | -0,024% | 59,0% | 57,6% | [-0,170%; +0,212%] |

## Decisione
Nessuna regola viene promossa:
- RS_accel e VolSurge_RS non mostrano un extra-rendimento distinguibile da zero.
- CMF_RS e OBV_RS hanno extra-rendimento negativo nel campione recente.
- Il piccolo vantaggio di hit rate di VolSurge_RS non si traduce in un vantaggio medio affidabile.

Non inserire questi quattro segnali nel modello operativo e non chiamarli segnali d'acquisto. La ricerca su queste quattro formulazioni è chiusa con esito negativo.

## Limiti
Questa è una ricerca storica esplorativa, non una validazione prospettica: campione recente definito per ETF, serie non perfettamente sincronizzate, possibili gap nei dati e nessuna simulazione di costi/slippage. Il bootstrap per cluster ETF non elimina tutta la dipendenza temporale tra eventi. Servirebbe un nuovo periodo out-of-sample, non un'ulteriore ottimizzazione sul medesimo campione, prima di qualsiasi uso operativo.
