# Stato del progetto

Aggiornato il 15 dicembre 2026.

- Repository autonomo: tutta la ricerca sui predictor resta in PREDICTORCHATGPT.
- Universo iniziale: 38 ETF, 38 ISIN distinti; ticker, venue e copertura storica ancora da verificare.
- Perimetro: esclusivamente **10 e 20 sedute future**.
- Il workflow qualità ha superato i test dopo l'aggiunta del controllo anomalie.
- Individuato un errore metodologico nell'audit precedente: NDIA aveva un intervallo di anni tra due prezzi, non un rendimento giornaliero. Il controllo ora distingue salti giornalieri e lacune di calendario.
- Gate qualità rivisto dopo l'analisi del run del 14/12: salti >=50% tra osservazioni ravvicinate e singoli gap >90 giorni bloccano la serie; gap ordinari >7 giorni sono warning, non esclusioni automatiche. Nessuna correzione automatica.
- SPEQ.MI è sospeso dalle metriche per il salto 49,32 -> 4.928,50 -> 49,40 dell'aprile 2025.
- NDIA.MI ha solo 147 osservazioni e una lacuna pluriennale; resta non valutabile.
- Run 49357410949: 38 ETF scaricati; 2 anomalie di prezzo su SPEQ.MI; gap ordinari presenti su più ETF; NDIA.MI ha 147 barre e un gap pluriennale. Il report viene ricalcolato con il gate graduato.
- Restano da completare: controlli anti-leakage ampliati, campioni non sovrapposti/HAC, holdout finale e correzione per multiple testing.
- Nessun predictor è validato; KAMAL5, KAMA Cloud, Heikin Ashi e foundation model verranno valutati dopo la stabilizzazione dei dati e delle baseline.
