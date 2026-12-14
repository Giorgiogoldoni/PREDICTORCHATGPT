# Motore baseline 10/20 sedute

Il primo motore è leggero e riproducibile. Scarica prezzi giornalieri Yahoo Finance con prezzi adjusted (auto_adjust=True), registra la copertura e produce previsioni walk-forward per ciascun ETF.

## Modelli inclusi
- zero: rendimento previsto nullo;
- historical_mean: media dei rendimenti log giornalieri osservati fino alla data, moltiplicata per l'orizzonte;
- momentum20 e momentum60: momentum passato scalato sull'orizzonte;
- kama_slope: pendenza della KAMA osservata nelle dieci sedute precedenti;
- donchian20: posizione rispetto al canale Donchian delle venti sedute precedenti, scalata per volatilità recente.

Ogni modello genera target separati a 10 e 20 sedute. La valutazione scarta le previsioni il cui target non è ancora maturato. Le date dei target sono sedute effettive della serie.

## Esecuzione
python scripts/run_baseline.py --period max

Output in reports/: data_coverage.csv, walkforward_predictions.csv e baseline_metrics_by_etf.csv. I risultati restano separati per ETF, orizzonte e modello.

## Limiti
- Yahoo Finance è una fonte gratuita, non istituzionale; ticker e venue devono essere verificati.
- Il motore usa prezzi adjusted ma non gestisce ancora completamente cambi valuta, sospensioni o anomalie del provider.
- Le previsioni giornaliere sono sovrapposte: le metriche sono descrittive, non test di significatività. Servono HAC o campionamento non sovrapposto e correzione per multiple testing.
- Chronos-3, TimesFM e KiT non sono ancora integrati. Nessun segnale operativo viene prodotto.
