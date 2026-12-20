# Ricerca segnale rialzista — 20 dicembre 2026

## Decisione
Nessuno dei tre candidati supera il confronto con il rendimento di riferimento nel periodo recente. Non promuovere alcun segnale a regola operativa di acquisto.

## Metodo
- Universo: 35 ETF con serie OHLC disponibili nell'archivio del run baseline 5/10/20.
- Segnale calcolato alla chiusura della seduta t.
- Entrata alla chiusura di t+1; uscita alla chiusura di t+6 (orizzonte di 5 sedute).
- Cooldown di 5 osservazioni per evitare segnali consecutivi dello stesso modello sullo stesso ETF.
- Riferimento: rendimento medio a 5 sedute dello stesso ETF nel quinto finale della propria serie; confronto per ETF e aggregazione sugli eventi recenti.
- Regole predefinite: (1) KAMA(10,2,30) con pendenza che passa da non positiva a positiva; (2) flip Supertrend(10,3) rialzista con momentum a 5 sedute positivo; (3) RSI(14) che recupera 30 con pendenza KAMA positiva.

## Risultati recenti
| Modello | Eventi | Rendimento segnale | Riferimento stesso ETF | Extra-rendimento | Decisione |
|---|---:|---:|---:|---:|---|
| KAMA5_turn | 1.017 | +0,274% | +0,273% | +0,001% | Non supera |
| Supertrend_flip_mom5 | 395 | +0,104% | +0,272% | -0,168% | Bocciato |
| RSI30_reclaim_KAMAup | 11 | +0,387% | +0,104% | +0,283% | Campione insufficiente |

## Conclusione
Non emerge un segnale rialzista validato a 5 sedute. Il risultato RSI è esplorativo e non utilizzabile per decisioni operative per la numerosità insufficiente. Non aggiungere questi segnali al modello operativo. Ogni nuova ricerca dovrà usare un'ipotesi distinta, parametri fissati prima del test e una validazione out-of-sample, senza ottimizzazione ripetuta sul medesimo campione.

## Limiti
I risultati derivano dalle serie OHLC archiviate nel run del 20/12/2026 e non costituiscono una validazione prospettica. Il benchmark è una media storica per singolo ETF e periodo, non un portafoglio investibile con costi e slippage. I dati dei singoli ETF possono avere date non perfettamente allineate.
