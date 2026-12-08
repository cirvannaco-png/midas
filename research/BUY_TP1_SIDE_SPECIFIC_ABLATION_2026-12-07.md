# BUY-specific TP1 capture ablation — 2026-12-07

Status: **research only; not approved for production**. Canonical EA source, risk controls, entry logic, BUY/SELL availability and live behavior were not changed.

## Question

Can increasing the first partial close from 40% to 60% on BUY positions improve realized profit while preserving completed-position win rate and entry frequency, without changing SELL exits?

## Method

- Platform: StrategyTune automated tick-level backtest.
- Instrument: IC Markets Gold CFD, ticker `Gold`.
- Timeframe: M15.
- Starting balance: USD 1,500 per independent fold.
- Baseline: Midas Gold Trend-Only Research Candidate v1, version 6, default 0.45 trend threshold and default exit configuration.
- Candidate: private duplicate; only the TP1 close fraction changed to 60% for BUY lots. SELL lots retained the baseline family-specific TP1 fraction. Entry logic, stop distance, TP1/TP2 R multiples, TP2 fraction, trailing, risk and daily limits were unchanged.
- Completed positions were reconstructed by grouping session rows on `openingFillId`; partial-close rows were not counted as separate entries.
- Runs were saved so session rows could be reconciled. Entry-map integrity passed, but the in-run close observer was incomplete in each fold; position outcomes were independently grouped from session rows.
- StrategyTune uses recorded bid/ask but has no commission, swap or slippage model. These results are not broker-net profitability evidence.

## Results

| Fold | Positions | Wins / losses | Position WR | Baseline net | 60% BUY TP1 net | Baseline PF | Candidate PF | Baseline max DD | Candidate max DD |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| 2026 Q2 | 19 | 15 / 4 | 78.9% | +$2.66 | +$2.63 | 1.530 | 1.524 | $2.36 | $2.73 |
| 2026 Q3 | 35 | 29 / 6 | 82.9% | +$2.86 | +$3.22 | 1.366 | 1.412 | $2.70 | $3.55 |
| 2026 Q4 partial (Oct 1–Dec 4) | 38 | 35 / 3 | 92.1% | +$8.34 | +$8.56 | 3.019 | 3.073 | $3.97 | $4.32 |
| **Descriptive total** | **92** | **79 / 13** | **85.9%** | **+$13.86** | **+$14.41** | — | — | **Not pooled** | **Not pooled** |

The 60% candidate added **$0.55 (+4.0%)** across the three independently reset folds. It preserved the same 92 positions and 79 wins / 13 losses as the baseline. This is a small retrospective improvement, not a proven edge.

## Direction split

| Fold | BUY baseline | BUY candidate | SELL baseline | SELL candidate |
|---|---:|---:|---:|---:|
| Q2 | -$1.71 | -$1.74 | +$4.37 | +$4.37 |
| Q3 | -$1.09 | -$0.73 | +$3.95 | +$3.95 |
| Q4 partial | +$2.20 | +$2.42 | +$6.14 | +$6.14 |

The BUY change improved Q3 and Q4 slightly but did not help Q2. SELL results were unchanged as intended.

## Decision

**Do not promote.** The candidate met the frequency and position-win-rate preservation checks on these historical folds and slightly improved aggregate net P&L/PF, but maximum drawdown increased in all three folds. The gain is modest and may be erased by broker costs or slippage.

## Next validation

1. Freeze the 60% BUY TP1 hypothesis before inspecting another holdout.
2. Obtain genuinely new IC Markets Gold M15 data beyond 2026-12-04; do not relabel existing Q4 data as OOS.
3. Re-run baseline and frozen candidate on the same new chronological window.
4. Reconcile every position by `openingFillId`, including partial closes, and compare BUY and SELL separately.
5. Apply commission, swap, realistic slippage and spread stress.
6. Replicate with native MT5 real ticks and then demo forward execution before any production change.

## Platform and repository constraints

- Latest checked StrategyTune Gold M15 data ends 2026-12-04.
- LONA account is Free with zero spendable credits and zero free optimizations; no new Gold performance backtest was available there.
- No canonical EA file, production defaults, live account or main branch was modified by this experiment.
