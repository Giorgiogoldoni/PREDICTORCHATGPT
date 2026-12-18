# Screening rolling drift shrinkage — 18 dicembre 2026

## Scopo
Dopo il risultato negativo del candidato ETS, è stato eseguito uno screening esplorativo di un'alternativa più parsimoniosa: media mobile dei rendimenti log giornalieri, moltiplicata per l'orizzonte e ridotta verso zero con un coefficiente di shrinkage.

## Metodo
- Dati: serie prezzi adjusted incluse nell'artifact baseline #78 (38 serie scaricate; 34 ETF eleggibili nel confronto storico aggregato).
- Origini e target: le stesse righe walk-forward del benchmark zero; target a 10 e 20 sedute.
- Stima causale: media dei rendimenti giornalieri fino alla data origine, su finestre mobili di 20, 40, 60, 120 e 252 osservazioni.
- Previsione: media mobile × orizzonte × shrinkage; coefficienti provati 0,25, 0,50 e 1,00.
- Metrica: errore assoluto medio; miglioramento paired definito come |actual| − |prediction − actual|. Positivo indica miglioramento rispetto allo zero.
- Lo screening usa lo stesso campione storico già esaminato: non è holdout, non è conferma inferenziale e non è una selezione valida per promozione.

## Esito dello screening
Il migliore tra i 15 settaggi provati è stato finestra 252 × shrinkage 0,50, ma il vantaggio è trascurabile:

| Orizzonte | MAE zero | MAE rolling drift | Miglioramento assoluto |
|---|---:|---:|---:|
| 10 sedute | 2,6618% | 2,6478% | 0,0140 punti percentuali |
| 20 sedute | 3,7573% | 3,7320% | 0,0253 punti percentuali |

Il miglioramento equivale a circa 1,4 punti base a 10 sedute e 2,5 punti base a 20 sedute. Gli altri settaggi hanno in generale peggiorato il benchmark; il vantaggio è molto inferiore a quello apparente della media storica expanding e non dimostra capacità direzionale.

## Decisione
- Non integrare questo candidato nel motore principale e non aggiungerlo al registro prospettico.
- Non dichiarare un predictor vincente sulla base di questo screening.
- Mantenere zero come benchmark di riferimento e historical mean come confronto.
- Qualsiasi ulteriore candidato dovrà essere specificato prima del test, confrontato sulle stesse origini e valutato con inferenza temporale/cross-section; la selezione finale resta demandata al holdout prospettico preregistrato.

## Provenienza
Artifact: `predictor-baseline-10-20-50284219528`, workflow ETF baseline #78, commit `fd3ad287906e51d81699027f1f976c3836a43f3c`.
