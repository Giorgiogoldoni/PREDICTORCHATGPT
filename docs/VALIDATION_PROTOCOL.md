# Protocollo di validazione

## 1. Domanda di ricerca
Un modello produce previsioni utili su ETF azionari, per categoria e orizzonte, rispetto a benchmark semplici e fuori campione?

## 2. Unità di analisi
L'unità primaria è la coppia **ETF × data di previsione × orizzonte**. I risultati dei singoli ETF non vanno confusi con quelli di panieri o portafogli.

Categorie da mantenere separate:
- geografici: USA, Europa, Cina, India, Giappone, emergenti e altri paesi/aree;
- globali;
- settoriali;
- tematici.

Deduplicare le share class quando possibile usando ISIN; documentare valuta, mercato, ticker e fonte. Non selezionare ETF in base alla performance del predictor.

## 3. Orizzonti
5, 10, 20 e 60 sedute di mercato. Un target è valutabile soltanto quando la data finale è effettivamente trascorsa e i dati sono disponibili.

## 4. Disegno temporale
1. Definire e salvare l'universo prima di esaminare i risultati.
2. Separare cronologicamente training, validation e test finale.
3. Usare walk-forward expanding o rolling, specificandone la finestra.
4. A ogni data, usare soltanto osservazioni disponibili a quella data.
5. Congelare feature, iperparametri e regole prima del test finale.
6. Conservare un holdout finale intatto; non usarlo per scegliere modelli.
7. Applicare embargo almeno pari all'orizzonte del target tra finestre sovrapposte quando necessario.

## 5. Benchmark obbligatori
- Previsione rendimento zero.
- Media storica calcolata solo sui dati passati.
- Drift/momentum semplice, con lookback dichiarato.
- Buy-and-hold come confronto di strategia, non come previsione puntuale.

Un modello complesso deve battere i benchmark pertinenti fuori campione, non soltanto un altro modello complesso.

## 6. Metriche
Riportare sempre numerosità, copertura e intervalli temporali:
- MAE e RMSE del rendimento previsto;
- errore rispetto ai benchmark;
- accuratezza direzionale e balanced accuracy;
- correlazione tra previsione e rendimento realizzato;
- calibrazione e copertura degli intervalli, per modelli probabilistici;
- risultati per ETF, categoria, orizzonte e regime.

Non aggregare rendimenti di ETF diversi senza esplicitare metodo e pesi. Non usare solo la percentuale di previsioni corrette.

## 7. Anti-leakage
- Feature laggate e allineate alla data di previsione.
- Indicatori calcolati senza centrare finestre o usare dati futuri.
- Normalizzazione stimata solo sul training.
- Target futuro escluso da ogni trasformazione.
- Nessun riempimento retroattivo con informazioni non disponibili allora.
- Test automatici sui confini temporali e sulle date di maturazione.

## 8. Multiple testing e selezione
Registrare tutti i modelli, gli orizzonti, gli ETF e le varianti provate. Evidenziare il rischio di data snooping; usare una procedura di correzione per confronti multipli quando il numero di test lo richiede. Una scelta fatta dopo aver visto i risultati è esplorativa, non confermativa.

## 9. Registro delle previsioni
Ogni previsione deve essere salvata prima del risultato con timestamp, ticker/ISIN, modello e versione, orizzonte, previsione, intervallo (se disponibile), feature cutoff e hash/configurazione. Non sovrascrivere previsioni storiche.

## 10. Criteri di promozione
Un modello può essere candidato alla fase successiva solo se:
- supera i controlli anti-leakage;
- ha copertura e campione adeguati;
- migliora benchmark predefiniti su holdout intatto;
- il miglioramento è stabile tra periodi e categorie, oppure il perimetro ristretto è dichiarato ex ante;
- il risultato è replicabile con configurazione congelata.

Nessuna promozione automatica a BUY/SELL. Anche un modello promosso resta uno strumento di supporto, non una garanzia di rendimento.
