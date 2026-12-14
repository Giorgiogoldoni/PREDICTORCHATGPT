# PREDICTORCHATGPT
### ETF Forecasting Research Laboratory

Laboratorio indipendente per studiare e validare previsioni quantitative su ETF. Il progetto non produce ancora segnali operativi e non alimenta BIGCHATGPT o Geografiachatgpt.

## Obiettivo
Valutare se modelli statistici e foundation model riescano a prevedere rendimenti e rischio degli ETF in modo **ripetibile, causale e migliore di benchmark semplici**.

## Principi non negoziabili
- Universo ETF definito prima dei test e suddiviso per categoria: geografici, tematici, globali e settoriali.
- Orizzonti separati: 5, 10, 20 e 60 sedute.
- Walk-forward e out-of-sample cronologico; nessun dato futuro nelle feature.
- Previsioni archiviate prima della maturazione del target.
- Benchmark obbligatori: rendimento zero, media storica, momentum semplice e buy-and-hold dove pertinente.
- Metriche sia di errore sia direzionali; risultati aggregati e per regime di mercato.
- Correzione per multiple testing e pubblicazione dei campioni effettivi.
- Nessuna promozione di un modello sulla base di pochi ETF o di un singolo periodo.
- Nessuna integrazione operativa nei repository esistenti senza validazione indipendente.

## Universo ETF

Il nucleo iniziale comprende i 22 ETF del catalogo FactorChatGPT, integrati da 16 benchmark/geografie/settori/temi selezionati dal catalogo core. Le fonti sono conservate separatamente e consolidate in `data/universe_registry.csv`. I ticker e la copertura storica del supplemento restano soggetti a verifica tecnica prima dei test.

Dettagli e regole: [docs/UNIVERSE.md](docs/UNIVERSE.md).

## Modelli in valutazione
| Modello | Ruolo | Stato iniziale |
|---|---|---|
| Baseline statistiche | Riferimento minimo obbligatorio | Da implementare |
| Chronos-3 | Forecast probabilistico generalista | Da valutare |
| TimesFM 2.5 | Baseline foundation model | Da valutare |
| KiT | Modello finanziario OHLCV | Da valutare; requisiti hardware/licenza da verificare |
| Ensemble | Combinazione di modelli | Ammesso solo se migliora OOS |

I modelli non sono considerati validati solo perché disponibili su GitHub o perché mostrano buoni risultati in-sample.

## Struttura
- `docs/`: protocollo, universo, criteri di promozione.
- `models/`: adapter e configurazioni dei modelli.
- `experiments/`: esperimenti distinti per orizzonte.
- `validation/`: walk-forward, holdout, benchmark e regimi.
- `reports/`: risultati riproducibili.
- `src/`: codice comune.
- `.github/workflows/`: controlli automatici.

## Avvio
Il primo workflow esegue controlli statici e test automatici. I test previsionali saranno attivati soltanto quando dataset, universo e protocollo saranno congelati.

## Stato del progetto
**Fase 0 — impianto e protocollo.** Nessun predictor ha ancora superato la validazione indipendente in questo repository.

## Licenze e modelli esterni
Le licenze dei repository e dei pesi esterni devono essere controllate separatamente prima di copiare codice, distribuire pesi o usare un modello in produzione. In particolare, verificare le condizioni di KiT e distinguere TimesFM 2.5 da versioni successive con termini differenti.

---
Aggiornamento iniziale: 2026-12-14.
