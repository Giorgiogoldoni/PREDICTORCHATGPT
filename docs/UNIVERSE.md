# Universo iniziale ETF

## Composizione congelata per la fase di ricerca

L'universo iniziale combina due fonti e due livelli distinti:

1. **FactorChatGPT (22 ETF)**: snapshot del catalogo `data/factor_universe.csv` di Factorchatgpt, importato senza selezionare i fondi in base alle performance.
2. **Supplemento di ricerca (16 ETF)**: selezione dal catalogo `core/data/tickers_universe.json` generato il 12 dicembre 2026. Aggiunge benchmark globali e rappresentanti geografici, settoriali e tematici.

Totale iniziale: **38 ETF / ISIN distinti**. Il file consolidato è `data/universe_registry.csv`; le due fonti restano separate nei rispettivi CSV.

## Copertura

- Factor: Equal Weight, Momentum, Value, Quality, High Dividend.
- Globali benchmark: MSCI World e MSCI ACWI.
- Geografici: USA, Europa, emergenti, Cina, India, Giappone e Asia-Pacifico ex Giappone.
- Settoriali: tecnologia, healthcare e semiconduttori.
- Tematici: robotica, AI/big data, cybersecurity ed energia pulita.

## Regole di utilizzo

- L'unità di identità è l'ISIN; ticker diversi della stessa share class non sono ETF distinti.
- Il gruppo FactorChatGPT è il nucleo richiesto. Il supplemento non sostituisce né modifica il catalogo originale.
- La categoria e il gruppo vanno mantenuti nei report: nessuna media aggregata che mescoli factor, geografie, settori e temi senza mostrare anche i risultati separati.
- Il supplemento deriva dal catalogo core, ma i campi di quotazione, valuta, storia prezzi e qualità dati devono essere ricontrollati. Il ticker Yahoo non costituisce da solo prova della quotazione corrente.
- Nessun ETF è escluso perché ha avuto performance deboli. Le esclusioni successive sono ammesse solo per criteri tecnici predefiniti (storia insufficiente, dati mancanti, share class duplicata) e devono essere registrate.
- Per la prima validazione, tutti gli ETF che superano i controlli dati entrano nel campione; non si sceglie ex post il sottoinsieme che favorisce un modello.

## Orizzonti e confronto

Ogni ETF è valutato separatamente esclusivamente a **10 e 20 sedute**. Gli orizzonti 5 e 60 sedute sono fuori dal perimetro corrente. I benchmark globali servono come riferimenti, non come sostituti dei singoli ETF geografici/tematici. I risultati si riportano per ETF, categoria e famiglia.

## Provenienza

- FactorChatGPT: https://github.com/Giorgiogoldoni/Factorchatgpt/blob/main/data/factor_universe.csv
- Catalogo core: https://github.com/Giorgiogoldoni/core/blob/main/data/tickers_universe.json (snapshot 2026-12-12)
- Mapping verificato nel registro: IWQU.MI e IEQU.MI sono le linee Borsa Italiana; MCEU è quotato su Euronext Paris e viene mappato a MCEU.PA (Xetra: MJMT.DE). Fonti: BlackRock, Borsa Italiana e Amundi, riportate nelle singole righe di `data/universe_registry.csv`.

**Stato:** universo iniziale definito, non ancora congelato definitivamente per il test finale finché non termina la verifica tecnica delle quotazioni e della copertura storica.
