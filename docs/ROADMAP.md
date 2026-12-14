# Roadmap

## Fase 0 — fondazioni
- [x] Repository pubblico e struttura iniziale.
- [x] Protocollo di validazione e registro modelli.
- [x] Universo ETF iniziale da FactorChatGPT e supplemento core.
- [ ] Verifica tecnica di ticker, quotazioni e copertura storica.
- [ ] Pipeline dati con controlli su split, duplicati e sedute mancanti.

## Fase 1 — baseline riproducibili
- [ ] Target e baseline per **10 sedute**.
- [ ] Target e baseline per **20 sedute**.
- [ ] Walk-forward causale, valutato separatamente per i due orizzonti.
- [ ] Registro immutabile delle previsioni.
- [ ] Report per categoria e singolo ETF.

## Fase 2 — motori tecnici e foundation model
- [ ] Baseline statistiche e tecniche: rendimento zero, media storica, momentum, ROC, KAMA/KAMA Cloud, KAMAL5 e Donchian.
- [ ] Adapter Chronos-3 e verifica CPU.
- [ ] Adapter TimesFM 2.5 e verifica licenza/dipendenze.
- [ ] KiT: studio separato di requisiti GPU, licenza e fattibilità.
- [ ] Confronto su identico universo, date, dati e target a 10/20 sedute.
- [ ] Ensemble solo se aggiunge valore fuori campione rispetto ai singoli modelli.

## Fase 3 — validazione
- [ ] Holdout cronologico intatto.
- [ ] Analisi per regime e categoria, separando 10 e 20 sedute.
- [ ] Correzione multiple testing e gestione della sovrapposizione dei target.
- [ ] Report di robustezza, copertura e limiti.

## Fase 4 — eventuale utilizzo
- [ ] Promozione valutata separatamente per ciascun orizzonte.
- [ ] Solo se i criteri di validazione sono soddisfatti.
- [ ] Nessuna integrazione nei repository operativi senza approvazione esplicita.

## Fuori perimetro
Gli orizzonti 5 e 60 sedute non fanno parte della ricerca primaria e non devono essere inclusi nei report comparativi principali.
