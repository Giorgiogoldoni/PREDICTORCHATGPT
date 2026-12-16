# Motore baseline 10/20 sedute

Il motore scarica prezzi giornalieri Yahoo Finance con prezzi adjusted (`auto_adjust=True`), registra copertura e produce previsioni walk-forward per ETF.

## Modelli inclusi
- zero: rendimento previsto nullo;
- historical_mean: media dei rendimenti log giornalieri disponibili alla data, moltiplicata per l'orizzonte;
- momentum20 e momentum60: momentum passato scalato sull'orizzonte;
- kama_slope: pendenza della KAMA osservata nelle dieci sedute precedenti;
- donchian20: posizione rispetto al canale delle venti sedute precedenti, scalata per volatilità recente.

Ogni modello genera target separati a 10 e 20 sedute. La valutazione scarta i target non ancora maturati e usa le sedute effettive della serie.

## Metriche
Per ETF, modello e orizzonte vengono riportati MAE, RMSE, skill rispetto al rendimento zero, accuratezza direzionale, balanced accuracy, copertura direzionale e correlazione. La baseline zero non esprime una direzione: le sue metriche direzionali sono N/A.

## Gate qualità dati
Prima di generare previsioni, il motore distingue:
- **Salto giornaliero anomalo:** variazione assoluta >=50% tra osservazioni distanti al massimo 7 giorni di calendario. L'ETF passa a `data_quality_review` e viene escluso dal calcolo fino alla revisione.
- **Lacuna storica ordinaria:** distanza superiore a 7 giorni e non superiore a 90 giorni di calendario. Non viene trattata come rendimento giornaliero; viene segnalata come `calendar_gap_gt_7_days`, ma non esclude automaticamente la serie. I target sono contati sulle osservazioni/chiusure effettivamente disponibili.
- **Lacuna grave:** una singola distanza superiore a 90 giorni blocca la serie per revisione (`data_quality_review`).
- **Storico insufficiente:** meno di 253 prezzi validi, quindi non produce previsioni.

Le anomalie non vengono mai corrette automaticamente. I prezzi originali del provider sono conservati nel report/artifact e la serie normalizzata close-only viene salvata in `data/prices/`. Il report `reports/price_quality_flags.csv` include data, rendimento (se è un vero intervallo giornaliero), distanza in giorni, tipo di anomalia e azione richiesta.

## Report
Il processo crea sempre `data_coverage.csv`, `walkforward_predictions.csv`, `baseline_metrics_by_etf.csv` e `price_quality_flags.csv`, anche quando non ci sono dati validi. Un ETF in revisione qualità non entra nelle metriche aggregate; un gap ordinario resta visibile come warning.

## Esecuzione
```bash
python scripts/run_baseline.py --period max
```

## Limiti aperti
- Yahoo Finance è una fonte gratuita, non istituzionale; ticker e venue devono essere verificati.
- Prezzi adjusted, cambi valuta, sospensioni e corporate action richiedono ulteriori controlli.
- I target giornalieri a 10/20 sedute si sovrappongono: servono campioni non sovrapposti o errori standard HAC/Newey-West, embargo e correzione multiple testing.
- Le previsioni non sono ancora archiviate in un registro immutabile prima della maturazione.
- Nessun modello è validato e nessun segnale operativo viene prodotto.

Aggiornamento: 2026-12-16.
