# Midas Exit-Model Research — H1 Selection / H2 Chronological Holdout

**Date:** 2027-01-02  
**Instrument:** Gold, IC Markets, M15  
**Account currency / starting balance:** USD / 10,000  
**Research script:** `Midas 4.2R OOS MFE Attribution Research`, compiled version 6, emitting v7 position-attribution records.

## Executive finding

A fixed 4R exit model with the existing early break-even trigger/lock (0.20R trigger, +0.15R lock) outperformed the current direction-specific trailing exit model in the held-out H2 2026 proxy tests. The candidate is promising, not production-qualified: pooled H2 profit factor was only 1.062, Q3 remained negative, average winning position remained much smaller than average losing position, and StrategyTune excludes broker commissions, swaps and slippage.

No EA exit parameters were changed or promoted by this report.

## Chronological protocol

- H1 2026 was used for model selection and exit-rule experiments.
- The selected fixed-4R / 0.20R break-even / +0.15R lock candidate was then evaluated on H2, split into Q3 and Q4 solely to stay below StrategyTune's 1,000 trade-operation limit.
- Q3 and Q4 are separate runs, each starting with USD 10,000. Pooled H2 statistics concatenate completed position rows; they are not a single continuously compounded account simulation.
- Every run used the same strategy-entry settings, both BUY and SELL enabled, and the same Gold/IC Markets/M15 source. Only the exit-model inputs changed.
- Every included candidate run used v7 entry-map output with `entryMapIntegrityValid=true`, no map overflow, and exact saved-session position reconciliation. Session rows were fully returned (`hasMore=false`).
- Profit factor and payoff are calculated from completed position P&L rows, not partial-close rows.

## H1 exit-model comparison

### Fixed 4R model vs current model

| Exit variant | Closed positions | Wins | Losses | Win rate | Net P&L | PF | Max DD |
|---|---:|---:|---:|---:|---:|---:|---:|
| Fixed 4R, model 3, BE 0.20 / lock 0.15 | 317 | 265 | 52 | 83.60% | +$132.68 | 1.294 | $108.04 |
| Current model 4, BE 0.20 / lock 0.15 | 318 | 266 | 52 | 83.65% | +$36.88 | not recomputed from a reconciled saved session | $70.10 |

The model-4 comparison row is a historical StrategyTune run with a false v6 entry-map integrity flag. Its aggregate engine statistics are shown only as a historical reference; it is excluded from validated position-ledger PF comparisons.

### Break-even trigger / lock sensitivity

All runs used fixed 4R model 3. Values are H1 2026. A positive lock is placed only after the specified favourable-R trigger.

| BE trigger | Lock | Closed positions | Win rate | Closed-row net P&L | PF | Average win | Average loss | Open at end |
|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| 0.20R | +0.15R | 317 | 83.60% | +$132.68 | 1.294 | $2.20 | $8.67 | 0 |
| 0.25R | +0.20R | 314 | 78.03% | -$70.31 | 0.882 | $2.15 | $8.65 | 0 |
| 0.30R | +0.25R | 314 | 74.84% | -$19.18 | 0.972 | $2.82 | $8.64 | 0 |
| 0.40R | +0.35R | 310 | 69.03% | -$76.03 | 0.906 | $3.42 | $8.41 | 0 |
| 0.50R | +0.15R | 309 | 63.11% | -$48.90 | 0.950 | $4.73 | $8.53 | 1 |
| 0.50R | +0.30R | 309 | 63.11% | -$1.32 | 0.999 | $5.00 | $8.57 | 1 |
| 1.00R | +0.15R | 301 | 46.18% | -$78.79 | 0.943 | $9.41 | $8.56 | 1 |
| 1.00R | +0.25R | 301 | 46.18% | -$61.04 | 0.956 | $9.55 | $8.57 | 1 |

The delayed break-even variants raised average winning trade size but destroyed win rate and did not improve expectancy. The existing 0.20R / +0.15R setting was the best of this tested set. The three variants with one open position at period end are closed-row diagnostics only; they are not complete all-position outcomes.

## H2 chronological holdout

### Quarterly results

| Period | Exit variant | Closed positions | Wins | Losses | Win rate | Net P&L | PF | Max DD |
|---|---|---:|---:|---:|---:|---:|---:|---:|
| Q3 2026 | Current model 4 | 172 | 134 | 38 | 77.91% | -$119.75 | 0.669 | $142.72 |
| Q3 2026 | Fixed 4R model 3 | 170 | 130 | 40 | 76.47% | -$87.52 | 0.766 | $188.01 |
| Q4 2026 | Current model 4 | 166 | 134 | 32 | 80.72% | +$20.41 | 1.078 | $55.99 |
| Q4 2026 | Fixed 4R model 3 | 165 | 133 | 32 | 80.61% | +$126.67 | 1.499 | $63.90 |

### Pooled H2 position-level comparison

| Exit variant | Closed positions | Wins | Losses | Win rate | Net P&L | PF | Average win | Average loss | Payoff |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| Current model 4 | 338 | 268 | 70 | 79.29% | -$99.34 | 0.841 | $1.96 | $8.92 | 0.220 |
| Fixed 4R model 3 | 335 | 263 | 72 | 78.51% | +$39.15 | 1.062 | $2.54 | $8.73 | 0.291 |

The fixed 4R candidate's pooled H2 P&L is +USD 39.15, with PF 1.062. Q3 was still loss-making (-USD 87.52), while Q4 was strongly positive (+USD 126.67). This is a modest positive holdout result, not evidence of stable edge across all regimes.

## Pooled 2026 diagnostic for the selected candidate

Concatenating the H1, Q3 and Q4 candidate position rows gives:

- 652 closed positions: 528 wins / 124 losses.
- 80.98% win rate.
- +USD 171.83 pooled closed-position P&L.
- PF 1.159.
- Average win USD 2.37; average loss USD 8.71; payoff ratio 0.272.
- BUY: 303 positions, +USD 75.37; SELL: 349 positions, +USD 96.46.

This is a pooled independent-run diagnostic, not a single continuous annual simulation. It confirms that both directions remain net positive in the pooled candidate sample, but it does not meet the 87% win-rate ambition and is nowhere near a realized 4.2R average winner.

## Why 4.2R remains unproven

The exit-independent 96-bar MFE observer is not realized P&L. The v7 risk denominator is the requested balance-risk budget, not broker-calculated realized stop risk. Therefore MFE percentages cannot be described as realized 4.2R wins.

For the selected candidate, the average winning position is USD 2.37 against an average losing position of USD 8.71. The payoff ratio is only 0.272. The headline win rate does not compensate for this asymmetry by a large margin.

## Release gates and unresolved engineering risks

1. **No parameter promotion:** do not copy the StrategyTune candidate into the production EA until native MT5 Strategy Tester parity is established for entry timing, stop modification, partial close, execution cost and broker fill semantics.
2. **Transaction costs:** StrategyTune proxy P&L excludes commissions, swaps and slippage. The edge may disappear after costs.
3. **Risk profile:** current small-account EA defaults still require explicit risk review: 15% minimum planned risk per non-Gold trade, 20% target risk per trade, 25% daily loss cap, 35% maximum drawdown and 20% portfolio open-risk cap. These are unusually aggressive and remain unchanged by this research.
4. **Calibration / multi-leg sizing:** calibration currently aggregates confidence buckets and uses sample-count gates. It lacks a persisted per-outcome chronology and independent OOS-validation proof for live multi-leg allocation. Do not interpret a high historical bucket win rate as validated probability.
5. **LONA:** connected account currently reports zero available backtest credits; no LONA results are claimed.
6. **No live approval:** these are StrategyTune research proxies only. No live or demo execution is approved by this report.

## StrategyTune run references

- H1 fixed 4R / BE 0.20 / lock 0.15: `fdd6123e-1892-4504-a2e9-4a291de8e2b4`
- Q3 current model 4: `9ce91d51-1593-4914-9129-45511a912255`
- Q3 fixed 4R model 3: `4feeb983-a08e-4111-9d13-518e15b87b62`
- Q4 current model 4: `838ea5b9-07cd-449b-9562-4eb15746cb4a`
- Q4 fixed 4R model 3: `0ad7a5eb-cdd6-4e11-85dd-393eaa4f2cdf`
- H1 BE sweep: `d79e03d8-eceb-477d-b798-22bf7469acee`, `003d86c3-713e-451b-abae-be640de6dc51`, `c517cbb4-b5ab-415b-b7d7-e54c6ea94b5b`, `87ec297b-720e-4200-aecd-6eac5e9e6afa`, `254a94f4-4547-45ec-bb87-251d1761a92e`, `73e87eb4-1b1a-40f7-96d9-31534168c811`, `9a7b3753-b873-467a-90bb-d6b1d59f11f1`.

