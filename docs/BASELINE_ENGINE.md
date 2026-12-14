# Motore baseline 10/20 sedute

Il motore scarica prezzi giornalieri Yahoo Finance con prezzi adjusted (`auto_adjust=True`), registra copertura e produce previsioni walk-forward per ETF.

## Modelli inclusi
- zero: rendimento previsto nullo;
- historical_mean: media dei rendimenti log giornalieri disponibili alla data, moltiplicata per l'orizzonte;
- momentum20 e momentum60: momentum passato scalato sull'orizzonte;
- kama_slope: pendenza della KAMA osservata nelle dieci sedute precedenti;
- donchian20: posizione rispetto al canale delle venti sedute precedenti, scalata per volatilità recente.

Ogni modello genera target separati a 10 e 20 sedute. La valutazione scarta i target non ancora maturati e usa le sedute effettive della serie.

## Metriche aggiornate
Per ETF, modello e orizzonte vengono riportati:
- MAE e RMSE;
- MAE della baseline rendimento zero e skill relativo (1 - MAE modello / MAE zero);
- accuratezza direzionale e balanced accuracy;
- copertura direzionale (quota di previsioni con segno non nullo);
- correlazione, numerosità e categoria.

La baseline zero non esprime una direzione: accuratezza direzionale e balanced accuracy sono quindi lasciate vuote (N/A), non conteggiate come errori. La balanced accuracy dei modelli direzionali è calcolata come media di sensibilità e specificità sui rendimenti positivi e negativi.

## Audit qualità dati
Il processo crea anche `reports/price_quality_flags.csv`. Ogni variazione giornaliera assoluta pari o superiore al 50% viene segnalata per revisione; non viene corretta o eliminata automaticamente. Una variazione anomala può dipendere da errore del provider, split, distribuzione o altro evento societario: va verificata prima di interpretare i risultati.

I report attesi sono sempre creati, anche se il download non produce previsioni: `data_coverage.csv`, `walkforward_predictions.csv`, `baseline_metrics_by_etf.csv` e `price_quality_flags.csv`.

## Esecuzione
```bash
python scripts/run_baseline.py --period max
```

## Limiti ancora aperti
- Yahoo Finance è una fonte gratuita, non istituzionale; ticker e venue devono essere verificati.
- Il motore usa prezzi adjusted ma non gestisce ancora completamente cambi valuta, sospensioni o anomalie del provider.
- Le previsioni giornaliere hanno target sovrapposti: le metriche restano descrittive. Prima di inferenze o promozioni servono campioni non sovrapposti o errori standard HAC/Newey-West, holdout intatto, embargo e correzione multiple testing.
- Le previsioni non sono ancora archiviate in un registro immutabile prima della maturazione.
- Nessun modello è validato e nessun segnale operativo viene prodotto.
