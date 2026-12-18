# Screening KAMA5 e KAMA Cloud — 18 dicembre 2026

## Scopo e perimetro
Screening esplorativo su 34 ETF eleggibili del run baseline #80. Il test usa le stesse origini e gli stessi rendimenti futuri a 10/20 sedute del report walk-forward. Non modifica il motore principale, non crea segnali operativi e non alimenta il registro prospettico.

## Definizioni implementate per lo screening
Queste sono proxy quantitative esplicite, non la replica di uno script proprietario TradingView:
- **KAMA5 slope:** log(KAMA(ER=5)_t / KAMA(ER=5)_{t-5}) × h/5.
- **KAMA Cloud gap:** log(KAMA(ER=5)_t / KAMA(ER=10)_t) × h/5.
- Per entrambe è stata provata anche una versione con shrinkage fisso 50% verso zero.
- KAMA usa la stessa ricorrenza del motore; tutte le osservazioni sono disponibili alla data origine. Prezzi adjusted del run #80.
- Valutazione su target maturati storici; finestre e coefficienti sono scelte di screening e non sono una validazione indipendente.

## Risultati aggregati
Media semplice delle metriche MAE per ETF; il benchmark zero è calcolato sulle stesse origini.

| Candidato | MAE 10d | Skill vs zero 10d | MAE 20d | Skill vs zero 20d |
|---|---:|---:|---:|---:|
| Zero | 2,669% | — | 3,700% | — |
| KAMA5 slope | 3,853% | -44,36% | 6,459% | -74,54% |
| KAMA5 slope × 0,50 | 3,039% | -13,84% | 4,570% | -23,51% |
| KAMA Cloud gap | 3,070% | -15,01% | 4,661% | -25,96% |
| KAMA Cloud gap × 0,50 | 2,779% | -4,11% | 3,946% | -6,63% |

Copertura: 34 ETF; 79.036 osservazioni ETF-origine a 10 sedute e 78.696 a 20 sedute. Balanced accuracy media per ETF dei candidati: circa 47,0–47,5% a 10d e 46,1–46,7% a 20d; correlazione media per ETF negativa in tutte le varianti (da -0,057 a -0,100).

## Robustezza temporale descrittiva
È stata anche isolata la parte finale del campione (ultime 20% delle date, dal 09/05/2023). Non è un holdout intatto: la scelta è successiva all'analisi del campione e serve solo come controllo descrittivo.
- KAMA Cloud gap × 0,50: MAE 2,643% contro 2,526% dello zero a 10d (skill -4,65%); 3,687% contro 3,442% a 20d (skill -7,10%).
- Anche in questa parte più recente il candidato resta peggiore del benchmark.

## Decisione
- **KAMA5 slope: respinto** come previsore quantitativo grezzo.
- **KAMA Cloud gap: respinto** come previsore quantitativo grezzo.
- Lo shrinkage attenua l'errore ma non lo porta sotto il benchmark zero.
- Nessuna delle varianti viene inserita nel motore, nel registro prospettico o nei segnali operativi.
- Il risultato non esclude un possibile uso di KAMA come filtro di regime o trigger d'ingresso/uscita; quello è un problema diverso dal prevedere direttamente il rendimento futuro. Per valutarlo servirà un backtest di strategia con regole, costi e benchmark preregistrati.

## Limiti e prossimi candidati
- Questo test non riproduce uno specifico script TradingView KAMA Cloud: per la fedeltà occorre la formula/codice originale.
- NLMS Adaptive Trend Filter e Pulse Mean Accelerator non sono stati ricostruiti dal solo nome: senza specifiche/codice si rischierebbe di testare un indicatore diverso.
- Il passo successivo è valutare KAMA come filtro di regime e raccogliere OHLC adjusted per testare Heikin Ashi + T3. PMA/NLMS restano sospesi fino a disponibilità delle formule originali.

## Provenienza
Artifact: `predictor-baseline-10-20-50286878780`, workflow baseline #80, commit `6402666dc2c72a3c33a2c441fbca485cd2bbdafd`.
