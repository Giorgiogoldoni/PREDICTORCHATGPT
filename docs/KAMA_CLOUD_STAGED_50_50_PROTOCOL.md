# KAMA Cloud 50/50 staged position experiment

Status: preregistered research specification; **not an operational signal**.
This experiment is separate from the existing KAMA regime, forecast ledger and predictor models.

## Hypothesis

A contraction of the cloud after a local width maximum can provide an earlier, partial position adjustment than waiting for the cloud colour to reverse. The strategy scales in and out in two equal tranches and has no fixed holding-period horizon.

## Frozen definitions

- Cloud components: the 19 KAMAs already used by the project, periods 5, 10, ..., 95.
- Cloud width at close t: `log(max(KAMA_5...KAMA_95) / min(KAMA_5...KAMA_95))`.
- A contraction event is the first close after a one-bar local width maximum: width[t-1] > width[t-2] and width[t] < width[t-1]. This is evaluated at the close; no future bar is used.
- Cloud colour uses the project's existing 19-component breadth regime: calculate each component's five-session log slope; GREEN when at least 60% of the 19 components are rising; RED when at least 60% are falling; otherwise NEUTRAL. Require at least 15 valid component slopes.
- A contraction trigger is actionable only if the colour at that close is RED for entry or GREEN for exit.
- Each contraction trigger can fire only once per colour phase. It rearms only after the colour changes. This prevents repeated 50% orders during a prolonged narrowing phase.
- Signals are calculated after the close and executed at the next available session's open. No same-close fills.

## Position state machine

Position is measured from 0% to 100% of the intended target allocation.

| Current state | Event | Action | New position |
|---|---|---|---:|
| 0% | First contraction while RED | Buy 50% | 50% |
| 50% | Colour turns GREEN | Buy remaining 50% | 100% |
| 100% | First contraction while GREEN | Sell 50% | 50% |
| 50% | Colour turns RED | Sell remaining 50% | 0% |

A colour reversal has priority over a contraction trigger on the same close. A direct RED-to-GREEN transition from 0% buys 100% only if the prior red contraction entry had already occurred; otherwise the colour confirmation buys 50% and the next eligible red/green cycle follows the state machine. Likewise, a GREEN-to-RED transition from 100% sells 50% only if the green contraction exit already occurred; otherwise the colour reversal closes the position. Neutral colour does not itself change the position and does not arm a new contraction trigger.

## Required comparisons

1. Staged 50/50 strategy above.
2. Benchmark A: buy 100% only on RED-to-GREEN; sell 100% only on GREEN-to-RED.
3. Benchmark B: buy 50% on RED contraction and sell 50% on GREEN contraction, without colour-confirmation tranches (diagnostic only).

## Evaluation

- Use the full eligible ETF universe fixed before the run; do not select ETFs after seeing results.
- Use adjusted OHLC prices. Signal at close t, fill at next session open; close any open position at the final available close for measurement only.
- Include realistic round-trip trading costs and slippage, with sensitivity analysis. Report gross and net results.
- Report CAGR, annualised volatility, maximum drawdown, exposure, turnover, number of completed trades, win rate, average trade return and time invested.
- Compare on identical dates and ETF set. Aggregate first by ETF, then across ETFs; also report per-ETF dispersion.
- Use chronological train/validation/test partitions. Freeze all definitions before opening the final holdout. Do not tune contraction thresholds or colour rules on the test sample.
- The system has no fixed 5-session exit horizon. Five sessions may be used only as a separate diagnostic, not as the strategy's holding period.
- Do not promote the strategy unless net results improve on the full-colour benchmark out of sample and the drawdown/turnover trade-off is acceptable.

## Important implementation safeguards

- Handle neutral states and gaps explicitly; do not forward-fill through missing sessions.
- No look-ahead: local maximum is confirmed only when the following contraction close is observed.
- No duplicate tranche in the same colour phase.
- Record every signal, execution price, position transition, cost and reason in an auditable event ledger.
- The existing KAMA regime and all other production logic remain unchanged.
