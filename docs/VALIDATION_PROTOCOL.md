# Protocollo di validazione

## 1. Domanda di ricerca
Un modello produce previsioni utili sui rendimenti degli ETF a **10 e 20 sedute future**, per singolo ETF e categoria, rispetto a benchmark semplici e fuori campione?

## 2. Unità di analisi
L'unità primaria è la coppia **ETF × data di previsione × orizzonte**. I risultati dei singoli ETF non vanno confusi con quelli di panieri o portafogli.

Categorie da mantenere separate:
- factor;
- geografici: USA, Europa, Cina, India, Giappone, emergenti e altre aree;
- globali;
- settoriali;
- tematici.

Deduplicare le share class quando possibile usando ISIN; documentare valuta, mercato, ticker e fonte. Non selezionare ETF in base alla performance del predictor.

## 3. Orizzonti di previsione
Il perimetro primario comprende esclusivamente:
- **10 sedute**: previsione del rendimento dal prezzo di chiusura alla data di previsione alla chiusura della decima seduta successiva;
- **20 sedute**: previsione del rendimento dal prezzo di chiusura alla data di previsione alla chiusura della ventesima seduta successiva.

I due orizzonti devono essere valutati separatamente. Non estrapolare risultati da 10 a 20 sedute o viceversa. Una previsione entra nelle metriche solo quando il relativo target è maturato e i dati finali sono disponibili. Gli orizzonti 5 e 60 sedute sono fuori perimetro e non devono essere inclusi nei report primari.

## 4. Disegno temporale
1. Definire e salvare l'universo prima di esaminare i risultati.
2. Separare cronologicamente training, validation e test finale.
3. Usare walk-forward expanding o rolling, specificandone la finestra.
4. A ogni data, usare soltanto osservazioni disponibili a quella data.
5. Congelare feature, iperparametri e regole prima del test finale.
6. Conservare un holdout finale intatto; non usarlo per scegliere modelli.
7. Gestire la sovrapposizione dei target a 10/20 sedute: usare errori standard robusti o campionamento non sovrapposto per l'inferenza, e documentare eventuali embargo tra training e validation/test.

## 5. Gate di qualità dei dati

Prima del calcolo delle previsioni, controllare la distanza in giorni di calendario tra prezzi consecutivi. Variazioni assolute >=50% con distanza <=7 giorni sono salti anomali e bloccano la serie fino a verifica. Intervalli >7 giorni sono lacune di calendario, non rendimenti giornalieri: vengono registrati come warning e non escludono automaticamente la serie, perché i target sono contati sulle osservazioni/chiusure effettivamente disponibili. Una singola lacuna >90 giorni blocca invece la serie per revisione (possibile storico mancante, sospensione o problema di mapping). Lo storico con meno di 253 prezzi validi non entra nel test baseline anche se non presenta altri flag. Non correggere o eliminare automaticamente i prezzi: conservare il dato originale e documentare l'esito della revisione.

## 6. Benchmark obbligatori
- Previsione rendimento zero.
- Media storica calcolata solo sui dati passati.
- Drift/momentum semplice, con lookback dichiarato.
- Buy-and-hold come confronto di strategia, non come previsione puntuale.

Un modello complesso deve battere i benchmark pertinenti fuori campione, non soltanto un altro modello complesso.

## 7. Metriche
Riportare sempre numerosità, copertura e intervalli temporali, separatamente per 10 e 20 sedute:
- MAE e RMSE del rendimento previsto;
- errore rispetto ai benchmark;
- accuratezza direzionale e balanced accuracy;
- correlazione tra previsione e rendimento realizzato;
- calibrazione e copertura degli intervalli, per modelli probabilistici;
- risultati per ETF, categoria e regime.

Non aggregare rendimenti di ETF diversi senza esplicitare metodo e pesi. Non usare solo la percentuale di previsioni corrette.

## 8. Anti-leakage
- Feature laggate e allineate alla data di previsione.
- Indicatori calcolati senza centrare finestre o usare dati futuri.
- Normalizzazione stimata solo sul training.
- Target futuro escluso da ogni trasformazione.
- Nessun riempimento retroattivo con informazioni non disponibili allora.
- Test automatici sui confini temporali e sulle date di maturazione.

## 9. Multiple testing e selezione
Registrare tutti i modelli, gli orizzonti, gli ETF e le varianti provate. Evidenziare il rischio di data snooping; usare una procedura di correzione per confronti multipli quando il numero di test lo richiede. Una scelta fatta dopo aver visto i risultati è esplorativa, non confermativa.

## 10. Registro delle previsioni
Ogni previsione deve essere salvata prima del risultato con timestamp, ticker/ISIN, modello e versione, orizzonte (10 o 20), previsione, intervallo (se disponibile), feature cutoff e hash/configurazione. Non sovrascrivere previsioni storiche.

## 11. Criteri di promozione
Un modello può essere candidato alla fase successiva solo se:
- supera i controlli anti-leakage;
- ha copertura e campione adeguati;
- migliora benchmark predefiniti su holdout intatto;
- il miglioramento è stabile tra periodi e categorie, oppure il perimetro ristretto è dichiarato ex ante;
- il risultato è replicabile con configurazione congelata.

La promozione va valutata separatamente per 10 e 20 sedute. Nessuna promozione automatica a BUY/SELL. Anche un modello promosso resta uno strumento di supporto, non una garanzia di rendimento.
