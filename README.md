# PREDICTORCHATGPT
### ETF Forecasting Research Laboratory

Laboratorio indipendente per studiare e validare previsioni quantitative su ETF. Il progetto non produce ancora segnali operativi e non alimenta BIGCHATGPT o Geografiachatgpt.

## Obiettivo
Valutare se modelli statistici, indicatori tecnici e foundation model riescano a prevedere i rendimenti degli ETF in modo **ripetibile, causale e migliore di benchmark semplici**.

## Perimetro principale
La ricerca è concentrata esclusivamente su:
- **10 sedute future**;
- **20 sedute future**.

I due orizzonti saranno testati e riportati separatamente. Gli orizzonti 5 e 60 sedute sono fuori dal perimetro primario.

## Principi non negoziabili
- Universo ETF definito prima dei test e suddiviso per categoria: factor, geografici, tematici, globali e settoriali.
- Walk-forward e out-of-sample cronologico; nessun dato futuro nelle feature.
- Previsioni archiviate prima della maturazione del target.
- Benchmark obbligatori: rendimento zero, media storica, momentum semplice e buy-and-hold dove pertinente.
- Metriche sia di errore sia direzionali; risultati aggregati e per regime di mercato.
- Correzione per multiple testing e gestione della sovrapposizione dei target a 10/20 sedute.
- Nessuna promozione di un modello sulla base di pochi ETF o di un singolo periodo.
- Nessuna integrazione operativa nei repository esistenti senza validazione indipendente.

## Universo ETF

Il nucleo iniziale comprende i 22 ETF del catalogo FactorChatGPT, integrati da 16 benchmark/geografie/settori/temi selezionati dal catalogo core. Le fonti sono conservate separatamente e consolidate in `data/universe_registry.csv`. I ticker e la copertura storica del supplemento restano soggetti a verifica tecnica prima dei test.

Dettagli e regole: [docs/UNIVERSE.md](docs/UNIVERSE.md).

## Modelli in valutazione
| Modello | Ruolo | Stato iniziale |
|---|---|---|
| Baseline statistiche | Riferimento minimo obbligatorio | Da implementare |
| Motori tecnici | ROC, momentum, KAMA/KAMA Cloud, KAMAL5, Donchian | Da implementare e validare |
| Chronos-3 | Forecast probabilistico generalista | Da valutare |
| TimesFM 2.5 | Foundation model generalista | Da valutare |
| KiT | Modello finanziario OHLCV | Da valutare; requisiti hardware/licenza da verificare |
| Ensemble | Combinazione di modelli | Ammesso solo se migliora OOS |

I modelli non sono considerati validati solo perché disponibili su GitHub o perché mostrano buoni risultati in-sample.

## Struttura
- `docs/`: protocollo, universo, criteri di promozione.
- `models/`: adapter e configurazioni dei modelli.
- `experiments/`: esperimenti separati per 10 e 20 sedute.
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
Aggiornamento: 2026-12-14.


## Motore di previsione 10/20 sedute

Il primo motore walk-forward confronta baseline rendimento zero, media storica, momentum 20/60, pendenza KAMA e Donchian 20. Le previsioni sono valutate solo quando i target a 10 o 20 sedute sono maturati. L'audit dati e i report sono descritti in [docs/BASELINE_ENGINE.md](docs/BASELINE_ENGINE.md). Il workflow GitHub Actions produce un artifact con copertura, previsioni e metriche; non genera segnali operativi.
