# Registro modelli

Questo registro distingue disponibilità tecnica, test esplorativo e validazione. Tutti i modelli devono essere valutati separatamente a **10 e 20 sedute**. Stato complessivo del registro: **non validato**. Nessun modello è promosso; tutti restano non validati.

| Modello | Uso previsto | Note operative | Stato |
|---|---|---|---|
| Rendimento zero | Benchmark minimo | Nessuna direzione; metriche direzionali N/A | Implementato; baseline |
| Media storica | Stima semplice del rendimento | Solo rendimenti disponibili alla data | Implementato; test esplorativo |
| Momentum 20/60 | Baseline trend | Lookback passato, nessun dato futuro | Implementato; test esplorativo |
| Pendenza KAMA | Feature trend adattiva | Pendenza calcolata solo su barre precedenti | Implementato; test esplorativo |
| Donchian 20 | Feature di canale | Canale su sedute precedenti; anomalia dati blocca ETF | Implementato; test esplorativo |
| KAMAL5 | Regola tecnica trend/uscita | Ricostruire regole esatte, evitare look-ahead e costi non necessari | Da implementare e validare |
| KAMA Cloud | Regime e direzione | Valutare contributo incrementale rispetto a KAMA semplice | Da implementare e validare |
| Heikin Ashi | Trasformazione/feature di trend | Non usare prezzi sintetici come prezzi negoziabili; target su close reali | Da implementare e validare |
| Chronos-3 | Forecast di serie temporali | Generalista; verificare costi e compatibilità CPU | Da valutare |
| TimesFM 2.5 | Forecast di serie temporali | Generalista; verificare dipendenze e licenza dei pesi | Da valutare |
| KiT | Forecast finanziario OHLCV | Requisiti GPU e AGPL-3.0 da considerare | Da valutare |
| Ensemble | Combinazione | Ammesso solo se supera i singoli componenti su holdout intatto | Non ammesso |

## Scheda obbligatoria per ogni modello
- Repository upstream e commit/versione.
- Licenza del codice e dei pesi.
- Requisiti hardware, memoria e runtime.
- Input richiesti e frequenza dei dati.
- Metodo di training/fine-tuning e provenienza dei dati.
- Parametri congelati e seed.
- Metriche OOS contro benchmark a 10 e 20 sedute.
- Risultati per ETF e categoria, copertura e numerosità.
- Limiti noti e categorie in cui non è stato testato.

## Regola di promozione
Un modello tecnico non viene promosso perché genera segnali visivamente convincenti. Deve migliorare le baseline su dati puliti, walk-forward e holdout intatto, con test anti-leakage e controllo della sovrapposizione dei target. Nessun modello genera automaticamente BUY/SELL.
