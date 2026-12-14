# Stato del progetto

Aggiornato il 14 dicembre 2026.

- Repository autonomo: tutta la ricerca sui predictor resta in PREDICTORCHATGPT.
- Universo iniziale: 38 ETF, 38 ISIN distinti; ticker, venue e copertura storica ancora da verificare.
- Perimetro: esclusivamente **10 e 20 sedute future**.
- Primo workflow baseline completato con successo; risultati esplorativi, nessun modello promosso.
- Motore aggiornato: metriche MAE/RMSE, skill rispetto a rendimento zero, balanced accuracy e copertura direzionale.
- Corretto il trattamento del predictor zero: non riceve più una falsa accuratezza direzionale pari a zero; le metriche direzionali sono N/A.
- Audit automatico: variazioni giornaliere assolute >=50% segnalate in price_quality_flags.csv senza correzioni automatiche.
- Report di copertura, previsioni e metriche creati anche quando non ci sono dati validi.
- Restano da completare: verifica anomalie storiche già note, mapping ticker/venue, test anti-leakage ampliati, valutazione non sovrapposta/HAC, holdout finale e multiple-testing.
- Nessun predictor è validato; KAMAL5, KAMA Cloud, Heikin Ashi e foundation model verranno valutati dopo la stabilizzazione dei dati e delle baseline.
