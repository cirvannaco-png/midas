# SELL-side exit interaction ablation — 2026-12-08

Status: **research only; not approved for production**. No canonical MQL5 source, risk controls, entry logic, BUY/SELL availability, live defaults or production behavior changed.

## Question

Can SELL positions improve realized profit by using a smaller first partial close and structural runner trailing, while BUY positions retain their current 40% TP1 and ATR trailing? Trade count and completed-position win rate must not be reduced to manufacture a higher accuracy figure.

## Method

- Platform: StrategyTune saved-session tick-level backtests.
- Instrument: IC Markets Gold CFD (Gold), M15.
- Starting balance: USD 1,500 per independent fold.
- Baseline: Midas Gold Exit Ablation Research v1, default 40% TP1 and ATR trailing on both sides.
- Candidate: private StrategyTune research fork, Midas Gold Side-Specific Exit Research v1 v3.
- Candidate BUY exits: unchanged family-specific 40% TP1 and ATR trailing.
- Candidate SELL exits: independent 20% TP1 close fraction and structural swing trailing.
- Entry logic, stop distance, risk settings, position sizing, TP1/TP2 R multiples, BUY/SELL permissions and daily limits were unchanged.
- Unique completed positions were reconstructed by grouping saved-session trade rows on openingFillId; partial close rows were not counted as separate entries.
- Every fold used the same dates and market data for baseline and candidate. Each fold was independently reset to USD 1,500.
- StrategyTune uses recorded bid/ask, but the available data does not include broker commission, swap or slippage. These are not broker-net results or native MT5 parity evidence.

## Results

| Fold | Variant | Positions | Wins / losses | Position WR | BUY net | SELL net | Total net |
|---|---|---:|---:|---:|---:|---:|---:|
| Q2 2026 (Apr 1–Jun 30) | Baseline | 19 | 15 / 4 | 78.9% | -$1.71 | +$4.37 | +$2.66 |
| Q2 2026 | SELL 20% + structural | 19 | 15 / 4 | 78.9% | -$1.71 | +$5.32 | +$3.61 |
| Q3 2026 (Jul 1–Sep 30) | Baseline | 35 | 29 / 6 | 82.9% | -$1.09 | +$3.95 | +$2.86 |
| Q3 2026 | SELL 20% + structural | 35 | 29 / 6 | 82.9% | -$1.09 | +$3.34 | +$2.25 |
| Q4 2026 partial (Oct 1–Dec 7) | Baseline | 38 | 35 / 3 | 92.1% | +$2.20 | +$6.14 | +$8.34 |
| Q4 2026 partial | SELL 20% + structural | 38 | 35 / 3 | 92.1% | +$2.20 | +$12.79 | +$14.99 |

Across these three independently reset folds, the candidate preserved the same **92 unique positions and 79 wins / 13 losses** as the baseline. The descriptive sum of net P&L increased from +$13.86 to +$20.85, a +$6.99 difference. This sum is not one continuous account and must not be interpreted as a portfolio return.

BUY results and outcomes were unchanged in every fold, as intended. The entire P&L difference came from SELL exits:
- Q2: +$0.95 improvement.
- Q3: -$0.61 deterioration.
- Q4 partial: +$6.65 improvement.

## Interpretation and decision

**Do not promote.** The candidate preserves both directions, trade count and position win rate in these samples, but the SELL exit benefit is regime-sensitive: positive in Q2, negative in Q3 and substantially positive in Q4. The Q4 period overlaps the repository's previously reserved 2026-11-13–2027-02-13 OOS window and is contaminated for any untouched-holdout claim. The historical StrategyTune feed does not provide commission, swap or slippage, and the candidate has not been reproduced in native MT5 real-tick testing.

The result is a testable research hypothesis, not evidence of a robust or production-ready edge. Do not change the canonical EA, disable BUY trades, or claim the 87% win-rate objective has been met.

## Next validation gates

1. Freeze the SELL exit hypothesis and pre-register the test before obtaining new market data.
2. Use genuinely fresh chronological data outside the reserved/contaminated interval; do not tune parameters on that holdout.
3. Compare baseline and candidate on the same broker feed and dates, with BUY and SELL reported separately.
4. Reconcile all positions by openingFillId; partial exits must roll up to one position.
5. Include commission, swap, realistic slippage, spread stress and broker-specific contract specifications.
6. Replicate the exact strategy behavior in native MT5 Strategy Tester using every-tick real ticks.
7. Reconcile tester deal exports to tester metadata and broker demo statements before any production consideration.

## Reproducibility

The candidate was created as a separate StrategyTune fork; its source is not the canonical EA. Saved-session trade rows used for the grouped calculations were:
- Q2 baseline: cigjmfw17vdhdbuytksvf3vm; candidate: o4beipneib43z0363er5lbrn.
- Q3 baseline: hmwn5rceb74v2znrbxrulbn1; candidate: lnytfh1dabwabdd5qzihfncz.
- Q4 baseline: vsa9v6xwbgh5qeo8xh8u1d66; candidate: mctbfux5utlxchhljjjikdtz.

The repository's reserved OOS interval remains untouched only to the extent no runs or tuning have accessed it; this Q4 run overlaps it, so that interval must be treated as contaminated for this research lineage.
