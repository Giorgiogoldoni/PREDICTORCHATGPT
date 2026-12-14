# Stato del progetto

Aggiornato il 14 dicembre 2026.

- Repository autonomo: tutta la ricerca sui predictor resta in PREDICTORCHATGPT.
- Universo iniziale: 38 ETF, 38 ISIN distinti; ticker, venue e copertura storica ancora da verificare.
- Perimetro: esclusivamente **10 e 20 sedute future**.
- Il workflow qualità ha superato i test dopo l'aggiunta del controllo anomalie.
- Individuato un errore metodologico nell'audit precedente: NDIA aveva un intervallo di anni tra due prezzi, non un rendimento giornaliero. Il controllo ora distingue salti giornalieri e lacune di calendario.
- Gate qualità: gli ETF con salti >=50% tra osservazioni ravvicinate o gap superiori a 7 giorni sono esclusi dal calcolo finché i dati non sono verificati; nessuna correzione automatica.
- SPEQ.MI è sospeso dalle metriche per il salto 49,32 -> 4.928,50 -> 49,40 dell'aprile 2025.
- NDIA.MI ha solo 147 osservazioni e una lacuna pluriennale; resta non valutabile.
- Il vecchio artifact ha 33 ETF con storico sufficiente, ma i risultati quantitativi pubblicati prima del gate qualità sono provvisori e non vanno usati per promuovere modelli.
- Restano da completare: verifica ticker/venue, controlli anti-leakage ampliati, campioni non sovrapposti/HAC, holdout finale e multiple-testing.
- Nessun predictor è validato; KAMAL5, KAMA Cloud, Heikin Ashi e foundation model verranno valutati dopo la stabilizzazione dei dati e delle baseline.
