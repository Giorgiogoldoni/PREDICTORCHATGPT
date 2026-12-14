# Registro modelli

Questo registro distingue disponibilità tecnica, test esplorativo e validazione. Lo stato iniziale di tutti i foundation model è **non validato**.

| Modello | Uso previsto | Note operative | Stato |
|---|---|---|---|
| Baseline zero | Rendimento atteso nullo | Benchmark minimo | Da implementare |
| Media storica | Stima semplice del rendimento | Solo finestra passata | Da implementare |
| Momentum | Baseline trend | Lookback da congelare | Da implementare |
| Chronos-3 | Forecast di serie temporali | Generalista; verificare costi e compatibilità CPU | Da valutare |
| TimesFM 2.5 | Forecast di serie temporali | Generalista; verificare dipendenze e licenza dei pesi | Da valutare |
| KiT | Forecast finanziario OHLCV | Requisiti GPU e AGPL-3.0 da considerare | Da valutare |
| Ensemble | Combinazione | Vietato finché i singoli componenti non sono valutati | Non ammesso |

## Scheda obbligatoria per ogni modello
- Repository upstream e commit/versione.
- Licenza del codice e dei pesi.
- Requisiti hardware, memoria e runtime.
- Input richiesti e frequenza dei dati.
- Metodo di training/fine-tuning e provenienza dei dati.
- Parametri congelati e seed.
- Metriche OOS contro benchmark.
- Limiti noti e categorie in cui non è stato testato.
