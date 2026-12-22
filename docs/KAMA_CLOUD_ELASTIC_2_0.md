# KAMA CLOUD ELASTIC 2.0

**Stato: modello sperimentale; non è un segnale operativo e non è promosso.**

## Obiettivo

Costruire la posizione in modo graduale durante il restringimento della KAMA Cloud rossa e completarla soltanto alla conferma verde. Il modello non impone un orizzonte temporale fisso.

## Definizioni congelate

- Componenti della nuvola: 19 KAMA con periodi 5, 10, ..., 95.
- Larghezza: `log(max(KAMA_5...KAMA_95) / min(KAMA_5...KAMA_95))`.
- Colore: breadth delle pendenze logaritmiche a 5 sedute. VERDE se almeno il 60% delle componenti valide sale; ROSSO se almeno il 60% scende; servono almeno 15 componenti valide. Negli altri casi il colore è NEUTRO.
- Primo restringimento confermato: prima chiusura con larghezza inferiore alla seduta precedente, dopo un massimo locale di larghezza confermato senza usare dati futuri.
- Segnale alla chiusura; esecuzione all'apertura della seduta successiva.

## Entrate

1. **25%** al primo restringimento confermato mentre la nuvola è ROSSA.
2. **25%** al successivo restringimento mentre la nuvola resta ROSSA. Se la larghezza si espande, la seconda tranche resta in attesa; può essere eseguita soltanto su un successivo restringimento in fase rossa.
3. **50%** al passaggio confermato della nuvola al VERDE. Questo completa la posizione al 100% e annulla eventuali tranche rosse non ancora eseguite.

La posizione massima è il 100%. Non si aggiungono tranche rosse oltre il 50%.

## Uscite

La regola di uscita **non è ancora approvata**. Il restringimento verde non deve produrre automaticamente una vendita definitiva: pendenza e velocità della nuvola sono variabili diagnostiche da testare. Il cambio al ROSSO resta un evento di uscita da confrontare con alternative meno premature. Finché il confronto non è completato, il report storico delle uscite va letto come esperimento, non come regola finale del modello.

## Confronti richiesti prima della promozione

- Entrata 25% + 25% + 50% contro ingresso 50% unico e tre tranche.
- Uscita al restringimento verde, uscita condizionata da pendenza/velocità e uscita soltanto al cambio rosso.
- Confronto con buy & hold e con il modello basato soltanto sul colore.
- Risultati per ETF e aggregati, drawdown, esposizione, turnover, numero di operazioni e operazioni in perdita.
- Holdout cronologico congelato e successiva osservazione prospettica. Nessun tuning sul periodo di test.

## Implementazione nel repository

Il confronto riproducibile delle entrate è eseguito da `scripts/backtest_kama_cloud_red_contraction_tranches.py`. Il workflow baseline lo esegue e archivia i CSV e il rapporto Markdown come artifact GitHub Actions. La variante da seguire come KAMA CLOUD ELASTIC 2.0 è `two_25`; `single_50` e `three_equal` restano controlli comparativi.

**Nota:** i risultati storici sono esplorativi, cost-free e descrittivi; non costituiscono validazione fuori campione né una raccomandazione d'investimento.
