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

## Audit separato delle uscite

Lo script `scripts/audit_kama_cloud_exit_variants.py` confronta cinque uscite mantenendo invariato il motore d'ingresso ELASTIC 2.0:

- **A_sell_50pp:** vendita di 50 punti percentuali di allocazione al primo restringimento verde confermato.
- **B_sell_25pp_twice:** due vendite distinte da 25 punti percentuali, ciascuna al successivo restringimento verde confermato; le vendite non possono superare la posizione detenuta.
- **C_red_only:** nessuna vendita parziale verde; uscita soltanto alla conferma rossa.
- **D_slope_accel_confirm:** vendita di 50 punti percentuali al primo restringimento verde solo se la pendenza del centro della nuvola su 5 sedute è non positiva e la sua accelerazione su 5 sedute è negativa.
- **E_current_production:** controllo della regola attuale: vendita di 50 punti percentuali al primo restringimento verde solo se la posizione è almeno al 100%, una sola volta per fase verde.

Le cinque varianti sono confrontate su storico completo e su holdout cronologico finale del 30%, con simulazione dell'holdout ripartita da liquidità e indicatori riscaldati sullo storico precedente. I segnali sono calcolati alla chiusura e negoziati all'apertura successiva. Il benchmark Buy & Hold usa le stesse date. Il test è cost-free e descrittivo; le operazioni ancora aperte alla fine del campione non entrano nel conteggio delle operazioni vinte/perse.

Il workflow baseline archivia come artifact i file `KAMA_CLOUD_EXIT_AUDIT.md`, `kama_cloud_exit_audit_by_etf.csv`, `kama_cloud_exit_audit_buy_hold.csv`, `kama_cloud_exit_audit_events.csv` e i riepiloghi. Il confronto ufficiale del 23/12/2026 ha completato con successo l'audit su 34 ETF idonei, con ultima seduta disponibile 23/12/2026. [Apri il run e scarica i report](https://github.com/Giorgiogoldoni/PREDICTORCHATGPT/actions/runs/51438641928). Nessuna variante viene promossa automaticamente: l'uscita resta sperimentale fino alla verifica prospettica e all'inclusione di costi realistici.
