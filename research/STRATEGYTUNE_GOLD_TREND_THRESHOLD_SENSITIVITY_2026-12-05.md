# Gold trend-only threshold sensitivity — 2026-12-05

Status: **research only; no native EA source, execution defaults, risk controls, or production behavior changed.**

## Decision

The 0.40 ATR trend-regime threshold is a promising research candidate, not an approved production setting. Its five-fold retrospective sensitivity results improve on the 0.45 default in pooled metrics, but Q1 remains negative and the threshold was selected after inspecting Q4 2026. It produced a marginally better Q4 2026 result than the 0.45 default, while the unrestricted continuation variant increased trade count substantially but materially worsened profit factor and drawdown. The threshold comparison is a single-period sensitivity test and is not independent evidence.

Do not port this StrategyTune candidate into the live EA yet. Any trading logic ultimately used by Midas must be incorporated into the canonical self-contained `development/EA/MedisTouch_v2.8.mq5` build and regenerated from the modular source. No StrategyTune or LONA Python strategy is a production EA artifact.

## Experiment design

- Instrument: IC Markets Gold CFD, M15.
- Platform: StrategyTune tick-level recorded bid/ask data.
- Starting balance: USD 1,500 for every independent fold.
- Account currency: USD.
- Candidate: `Midas Gold Trend-Only Research Candidate v1`, version 6, script `h345lkflaiy1h993tqu2wjjr`.
- Longs and shorts were both enabled for all reported runs.
- The default candidate uses `trendOnlyContinuation=true`, `trendOnlySingleSwing=true`, and `trendRegimeMinSlopeATR=0.45`.
- Completed positions were reconstructed from saved-session rows grouped by `openingFillId`; partial close rows were not counted as separate entries.
- StrategyTune includes recorded bid/ask movement, but does not model broker commission, slippage, or swap. These results are not cost-complete and are not native MT5 parity evidence.

## Default 0.45 candidate — chronological folds

| Fold | Completed positions | Wins / losses | Position win rate | Net P&L | Profit factor | Max closed-position drawdown |
|---|---:|---:|---:|---:|---:|---:|
| 2025 Q4 (Oct 1–Dec 31) | 40 | 30 / 10 | 75.0% | -$0.86 | 0.931 | $3.63 |
| 2026 Q1 | 6 | 4 / 2 | 66.7% | -$1.22 | 0.534 | $2.23 |
| 2026 Q2 | 19 | 15 / 4 | 78.9% | +$2.66 | 1.530 | $2.36 |
| 2026 Q3 | 35 | 29 / 6 | 82.9% | +$2.86 | 1.366 | $2.70 |
| 2026 Q4 partial (Oct 1–Dec 4) | 38 | 35 / 3 | 92.1% | +$8.34 | 3.019 | $3.97 |
| **Pooled descriptive total** | **138** | **113 / 25** | **81.9%** | **+$11.78** | **1.367** | **Not pooled** |

The pooled result sums independent $1,500 fold simulations; it is not one continuous account. Drawdown is therefore reported per fold, not concatenated across resets. The candidate failed to make money in two of the five folds and did not achieve the 87% target across the pooled position sample.

Pooled direction split:
- Long: 83 positions, 64 wins, 19 losses, net -$1.53.
- Short: 55 positions, 49 wins, 6 losses, net +$13.31.

Both directions remained enabled. This is a regime/sample observation, not authorization to disable BUY. The long side was negative in Q1–Q3 but positive in the partial Q4 fold, which argues against a permanent directional ban.

## Q4 2026 threshold sensitivity

All rows below use the same IC Markets Gold M15 window, 2026-10-01 through 2026-12-04, $1,500 independent starting balance, and both directions enabled. Only the continuation regime gate/threshold changed.

| Configuration | Positions | Wins / losses | Win rate | Net P&L | PF | Max closed-position drawdown |
|---|---:|---:|---:|---:|---:|---:|
| Trend threshold 0.45 (default) | 38 | 35 / 3 | 92.1% | +$8.34 | 3.019 | $3.97 |
| Trend threshold 0.40 | 39 | 36 / 3 | 92.3% | +$8.56 | 3.073 | $3.75 |
| Trend threshold 0.35 | 43 | 39 / 4 | 90.7% | +$8.14 | 2.502 | $5.04 |
| Continuation trend gate off | 69 | 58 / 11 | 84.1% | +$7.86 | 1.569 | $8.71 |
| Transition-only continuation | 16 | 13 / 3 | 81.3% | +$4.23 | 2.590 | $1.65 |

The 0.40 result is only marginally ahead of 0.45. The 0.35 setting added 13% more positions than 0.45 but reduced PF and increased drawdown. Disabling the continuation trend gate added 82% more positions than the 0.45 setting, but win rate fell by 8 percentage points, PF nearly halved, and closed-position drawdown more than doubled. The transition-only variant traded too infrequently to satisfy the frequency objective.

These thresholds were evaluated after observing this period; the Q4 sensitivity table is exploratory and must not be treated as an unbiased parameter-selection exercise.


## 0.40 threshold cross-fold follow-up

After the Q4 sensitivity screen, the 0.40 threshold was rerun on the four earlier chronological folds using the same candidate, instrument, timeframe, $1,500 independent starting balance, and both directions enabled. This is a retrospective sensitivity comparison, not a clean independent holdout: the threshold was selected after inspecting Q4 2026.

| Fold | Completed positions | Wins / losses | Position win rate | Net P&L | PF | Max closed-position drawdown |
|---|---:|---:|---:|---:|---:|---:|
| 2025 Q4 | 45 | 35 / 10 | 77.8% | +$2.20 | 1.176 | $3.48 |
| 2026 Q1 | 7 | 4 / 3 | 57.1% | -$2.47 | 0.362 | $3.48 |
| 2026 Q2 | 22 | 18 / 4 | 81.8% | +$3.22 | 1.641 | $2.13 |
| 2026 Q3 | 40 | 34 / 6 | 85.0% | +$9.36 | 2.198 | $1.80 |
| 2026 Q4 partial | 39 | 36 / 3 | 92.3% | +$8.56 | 3.073 | $3.75 |
| **Pooled descriptive total** | **153** | **127 / 26** | **83.0%** | **+$20.87** | **1.626** | **Not pooled** |

For the same five periods, the 0.45 default had 138 positions, 113 wins / 25 losses, 81.9% win rate, +$11.78 pooled P&L and PF 1.367. The 0.40 setting therefore added 15 completed positions (+10.9%) and improved the pooled descriptive metrics. This is encouraging, but the Q1 fold remained materially negative (57.1%, -$2.47, PF 0.362), and the 0.40 threshold was selected after viewing the later Q4 period. These numbers are not a forward validation and do not satisfy the 87% objective.

Direction split for 0.40 across the five folds:
- Long: 90 positions, 70 wins / 20 losses, +$0.58.
- Short: 63 positions, 57 wins / 6 losses, +$20.29.

BUY and SELL remain enabled. The pooled short-side advantage is strong enough to investigate by regime, but not to justify a permanent long-side ban. The Q1 loss and the fact that the 0.40 parameter was selected post hoc prevent promotion.

## Entry outcome diagnostics — continuation frequency lab

A separate matched Q2 2026 ablation used `Midas v2.14 Trend-Continuation Frequency Lab`, script `gxd1a9kd9srqr0ca0cvpq809`, with the same $1,500 balance and IC Markets Gold M15 window.

- Continuation fallback disabled: zero entries.
- Continuation fallback enabled: 96 closed rows grouped into 48 completed positions; 38 wins and 10 losses; 79.2% position win rate; net -$0.37; PF 0.976; maximum closed-position drawdown $6.68.
- The in-run close observer missed two close events, so its own position attribution flag was invalid. Saved-session rows grouped by `openingFillId` were used instead.

Entry-time excursion means for those 48 positions:
- Winners: mean MAE 0.31R; mean MFE 0.72R.
- Losers: mean MAE 0.91R; mean MFE 0.15R.
- Mean quality score was 80.5 for winners and 85.2 for losers.

This sample suggests early adverse excursion and failure to develop favourable excursion are more discriminating than the current quality score. It does **not** prove that an early-loss clamp is profitable; prior clamp tests did not repair the negative Q2 fold. Treat this as a feature-selection hypothesis for preregistered tests, not an entry filter.

## LONA cross-check

The connected LONA account reported zero spendable credits, so no new Gold performance backtest could be submitted. The saved `Midas Touch 2 — Regime-Gated Dual-Lane Research Validator` v1.0.5 did complete LONA's fixed dry-run smoke test on its standard 500-bar daily AAPL dataset with no runtime error. That only checks basic strategy execution on the dry-run fixture; it is not a Gold test, profitability result, or broker validation.

## Promotion gates

Do not promote the 0.40 threshold or any directional filter until all of the following are satisfied:

1. Re-run the candidate and baseline across multiple fresh chronological Gold folds, including both range and trend regimes, with a preregistered threshold and unchanged risk settings.
2. Preserve trade frequency as well as expectancy; do not select a threshold solely because it raises win rate.
3. Reconcile every completed position by `openingFillId`, and reject incomplete export/attribution coverage.
4. Apply broker commission, swap, realistic slippage and incremental spread stress. StrategyTune's current proxy is not cost-complete.
5. Replicate in native MT5 Strategy Tester using real ticks and the selected broker's symbol specifications, KES sizing, margin admission, partial closes, stop modifications and restart recovery.
6. Run broker demo execution and statement reconciliation before any live consideration.

**Conclusion:** keep the canonical EA unchanged. The 0.40 threshold is a research lead, not an edge proven for live use. BUY and SELL remain enabled. The 87% objective remains unmet across the five-fold sample.
