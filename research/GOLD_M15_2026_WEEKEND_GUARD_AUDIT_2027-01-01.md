# Gold M15 4.2R Research — Weekend Exposure Guard Audit

**Date:** 2027-01-01  
**Instrument:** Gold (IC Markets)  
**Timeframe:** M15  
**Research script:** `Midas 4.2R OOS MFE Attribution Research`, StrategyTune script ID `ugj8g2e1hgjmgx7s0gqxj0s1`, version 2  
**Starting balance per independent run:** USD 10,000  
**Purpose:** Compare the existing configuration with `avoidWeekendExposure=true` and `fridayCutoffHourUTC=17`.

## Executive result

Neither configuration demonstrated profitability over the tested 2026 windows. The weekend guard did not materially improve aggregate gross results and is **not promoted**. These are research simulations, not broker-validated results or production EA validation.

| Window | Configuration | Trades | Wins | Losses | Win rate | Gross P&L (USD) | Max DD (USD) | MFE telemetry integrity |
|---|---|---:|---:|---:|---:|---:|---:|---|
| H1 (Jan-Jun) | Baseline | 318 | 266 | 52 | 83.65% | +36.88 | 70.10 | Invalid |
| H1 (Jan-Jun) | Weekend guard | 303 | 249 | 54 | 82.18% | +1.20 | 78.11 | Invalid |
| Q3 (Jul-Sep) | Baseline | 172 | 134 | 38 | 77.91% | -119.75 | 142.72 | Valid |
| Q3 (Jul-Sep) | Weekend guard | 170 | 133 | 37 | 78.24% | -115.65 | 137.00 | Valid |
| Q4 (Oct-Dec) | Baseline | 178 | 145 | 33 | 81.46% | +35.09 | 56.48 | Valid |
| Q4 (Oct-Dec) | Weekend guard | 169 | 140 | 29 | 82.84% | +63.39 | 51.06 | Valid |

Win rates are computed from completed-position outcomes reported by the StrategyTune strategy engine, not partial-close rows.

## Aggregated arithmetic (not a compounded portfolio curve)

Across the independent windows:

- Baseline: 668 trades, 545 wins, 123 losses, 81.59% win rate, arithmetic gross P&L sum -$47.78.
- Weekend guard: 642 trades, 522 wins, 120 losses, 81.31% win rate, arithmetic gross P&L sum -$51.06.

Each segment starts from USD 10,000 independently. Therefore, summing segment P&L is a comparison aid only; it is **not** a sequentially compounded annual return or a valid annual maximum drawdown.

## Integrity and execution caveats

1. H1 baseline and H1 weekend-guard runs returned `entryMapIntegrityValid=false`. Their core trade/P&L outputs are reported, but their custom entry-to-MFE/MAE attribution fields must not be trusted until the mapping defect is diagnosed.
2. Q3 and Q4 runs returned `entryMapIntegrityValid=true`.
3. Full-year and H2 six-month attempts reached StrategyTune's 1,000 order-operation limit and were incomplete. The final window comparison therefore uses independent H1, Q3 and Q4 runs; the incomplete full-range outputs are excluded.
4. StrategyTune models recorded bid/ask data but does not model commission, swap or additional slippage. The results are not net-of-all-costs.
5. StrategyTune is a research proxy. It does not replace native MT5 Strategy Tester validation with broker-specific real ticks, commission, swap, slippage stress, broker UTC/DST handling, and the EA's execution ledger.
6. The test is one instrument and one timeframe. It does not establish cross-market robustness.

## Decision

- Do not promote the weekend guard as a profitability improvement on this evidence.
- Retain it as a risk-control candidate for native MT5 testing, where gap-risk mitigation should be evaluated separately from strategy expectancy.
- Diagnose H1 `entryMapIntegrityValid=false` before using the custom MFE/MAE telemetry for exit optimisation.
- Do not tune toward the 87% headline win rate or 4.2R target-hit count in isolation. Optimise completed-position net expectancy, payoff ratio, profit factor, drawdown and trade frequency after realistic costs.
- Keep BUY and SELL enabled; report side-specific cohorts separately.

## Next engineering gates

1. Implement a broker-timezone-aware Friday entry cutoff and pre-weekend flatten policy in the canonical MQL5 EA, scoped strictly to this EA's magic number and symbol. Cancel managed pending orders and verify close acknowledgements; never assume a close succeeded.
2. Add deterministic tests for Friday cutoff boundaries, DST/broker offset changes, Monday reopening, non-managed positions, pending orders, partial fills, and close failures.
3. Upgrade calibration persistence with event timestamps and decision/model/weight/regime versions. Fail closed for allocation changes until prior out-of-sample samples pass calibration and uncertainty checks.
4. Reconcile strategy selection so continuation and breakout attribution are separate and one selector is authoritative.
5. Run matched native MT5 Strategy Tester baselines and ablations with real ticks, costs, margin checks and completed-position ledger joins.
6. Run chronological walk-forward and untouched out-of-sample validation. Promote only when all folds pass predeclared net expectancy and risk gates.

## Run references

- Full-year baseline (incomplete; stopped at 1,000 order operations): `6d2df5f7-da63-4e7b-970b-45b2b9e8c852`.
- Full-year weekend guard (incomplete; stopped at 1,000 order operations): `4b4a5e8d-7033-4677-b046-fd607e8e953e`.
- H1 baseline: `52cffdfa-e47b-40c2-8b81-bfa3368c4649`.
- H1 weekend guard: `3671eb91-9667-4118-a486-f49f8c6a2ba4`.
- Q3 baseline: `0dbcf4e4-8046-4663-8e38-bd3141801d87`.
- Q3 weekend guard: `d0ba222b-03e3-4b16-8d29-50713911fc27`.
- Q4 baseline: `07a0b5df-27c1-42eb-9859-2acfb668afa8`.
- Q4 weekend guard: `97685e06-cc44-4da3-be6d-2d0a4d90807f`.
