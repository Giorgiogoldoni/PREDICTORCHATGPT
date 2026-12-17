# Protocollo holdout prospettico e registro previsioni

Aggiornato: 17 dicembre 2026.

## Obiettivo

Avviare una valutazione realmente prospettica. Le analisi storiche fino al 17 dicembre 2026 sono considerate esplorative e già esaminate: **non sono un holdout intatto**. Nessun risultato precedente può essere riclassificato come test finale.

## Registro immutabile

Il workflow baseline genera, per ogni ETF eleggibile, l'ultima previsione disponibile a 10 e 20 sedute e la aggiunge a `archive/forecast_ledger.csv`.

Ogni riga conserva:
- ticker Yahoo, ISIN e categoria;
- data origine e close osservato all'origine;
- orizzonte, nome modello e previsione numerica;
- fingerprint SHA-256 del motore `engine.py`;
- commit Git, run ID e timestamp UTC di acquisizione.

Chiave univoca: `ticker + origin_date + horizon + model`. La prima previsione registrata vince: le esecuzioni successive non possono riscriverla. Il workflow committa il registro nel repository e include una copia nell'artifact del run. L'archivio persistente Git è la fonte primaria; gli artifact sono copie di controllo.

## Inizio e durata

Il holdout prospettico inizia **solo dopo il primo run del nuovo workflow che termina con successo e committa almeno una riga nel registro**. La data effettiva di inizio sarà la prima `origin_date` effettivamente archiviata, non la data di questo documento.

Durata minima: fino al 30 giugno 2027 e comunque non meno di 100 origini maturate per modello/orizzonte sui dati eleggibili. Le previsioni a 20 sedute diventano valutabili solo dopo che sono disponibili 20 nuove osservazioni di mercato dalla data origine.

## Congelamento dei modelli

- Le previsioni sono associate al fingerprint del motore. Un fingerprint diverso identifica una versione diversa e non può essere aggregato silenziosamente con la versione iniziale.
- Durante il periodo di holdout non si modificano feature, parametri, universo, criteri di eleggibilità o regole di valutazione dei modelli primari.
- Nuovi indicatori (KAMA Cloud, KAMAL5, Heikin Ashi + T3, PMA, NLMS) sono esperimenti separati e non possono sostituire i modelli primari in base ai risultati osservati nell'holdout.
- I foundation model (Chronos-3, TimesFM) richiedono un protocollo/versione separati e non entrano retroattivamente nel confronto primario.

## Confronti e metriche predefiniti

Confronti primari contro previsione zero:
1. Historical mean;
2. Momentum 20 e Momentum 60;
3. KAMA slope;
4. Donchian 20;
5. Ridge ML, mantenuto come candidato sperimentale già respinto nel test storico.

Metriche primarie: MAE e skill MAE rispetto allo zero. Metriche secondarie: RMSE, balanced accuracy, copertura direzionale e correlazione. I risultati vanno pubblicati per ETF e categoria oltre che pooled; l'aggregazione pooled non deve nascondere la dispersione cross-sectional.

Inferenza: differenze paired di perdita sulle stesse origini; dipendenza temporale gestita con HAC e block bootstrap; dipendenza cross-sectional valutata con inferenza panel/clustering. Correzione Holm per confronti multipli sui modelli e orizzonti dichiarati. Gli intervalli e i test sono descrittivi finché il disegno panel non supera i controlli di robustezza.

## Maturazione dei target

Il registro conserva le previsioni, non riscrive il loro valore quando il target matura. La valutazione futura dovrà associare ogni origine alla chiusura della decima/ventesima osservazione successiva e calcolare il rendimento logaritmico usando prezzi coerenti e la stessa versione adjusted per entrambe le date. Le anomalie di prezzo, le corporate action e i gap gravi mantengono le regole di blocco già definite. Non si presume che il close originario archiviato sia sufficiente per ricostruire da solo il total return dopo future corporate action.

## Condizioni per promuovere un modello

Nessun modello sarà promosso sulla base di accuratezza direzionale grezza o di un solo risultato pooled. Deve:
- migliorare il MAE rispetto allo zero nel periodo prospettico;
- mostrare un vantaggio robusto a 10 e/o 20 sedute, senza deterioramento grave nell'altra scadenza;
- mantenere risultati non concentrati in pochi ETF o in una sola categoria;
- superare controlli di inferenza, multiple testing, qualità dati e stabilità;
- essere replicabile con codice e fingerprint pubblicati.

Le previsioni probabilistiche e gli intervalli saranno introdotti solo dopo una fase separata di calibrazione rolling e verifica della copertura. Fino ad allora non si pubblicano probabilità non calibrate.

## Limiti attuali

La pipeline archivia le previsioni più recenti e impedisce sovrascritture per la stessa chiave. Non è ancora implementato il processo automatico che associa i target maturati, produce il report prospettico e applica l'inferenza panel completa. Il holdout non è quindi dichiarato avviato finché non è verificato il primo commit riuscito del registro e non è attivo il successivo processo di maturazione.
