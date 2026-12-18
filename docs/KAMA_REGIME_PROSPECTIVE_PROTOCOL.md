# Protocollo prospettico separato — KAMA Cloud regime

Aggiornato: 18 dicembre 2026.

## Regola congelata
- Bullish (+1): KAMA(ER=5) > KAMA(ER=10) e KAMA(ER=5) > KAMA(ER=5) di cinque sedute prima.
- Bearish (-1): entrambe le disuguaglianze invertite.
- Neutral (0): tutti gli altri casi.
- La regola è calcolata alla chiusura dell'origine usando solo prezzi adjusted disponibili fino a quella data.
- Ogni origine genera due osservazioni, con orizzonte di 10 e 20 sedute.

## Separazione dai predictor di rendimento
Il regime è una classificazione direzionale, non una previsione di rendimento. È archiviato in `archive/kama_regime_ledger.csv` e valutato in `archive/kama_regime_evaluations.csv`, separatamente dal forecast ledger e dalle metriche MAE. Non convertire gli stati in numeri di rendimento.

## Maturazione e metriche
Un esito è valutato solo dopo h barre valide successive all'origine. Si escludono gap calendario >7 giorni, variazioni giornaliere assolute >=50% e target a rendimento esattamente nullo. Si riportano:
- numero di esiti maturati;
- coverage dei segnali non neutrali;
- directional accuracy sui soli segnali attivi;
- balanced accuracy (sensibilità rialzista e specificità ribassista);
- precisione bullish e bearish.

Le metriche sono descrittive finché non si accumulano origini sufficienti. Target sovrapposti, dipendenza temporale e cross-section ETF impediscono di interpretare i primi valori come prova statistica. Nessun tuning dei parametri sul registro prospettico.

## Gate
Nessun uso operativo prima del 30/06/2027 e di almeno 100 origini maturate per orizzonte. Una modifica della regola richiede una nuova versione e un nuovo registro, senza sovrascrivere i risultati precedenti.
