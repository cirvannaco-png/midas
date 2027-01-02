# StrategyTune BE-trigger sensitivity — 2027-01-02

## Decision

**Reject the 0.25R symmetric break-even trigger candidate. Retain 0.20R as the research baseline; do not promote either setting to the EA from this proxy test.**

This was one controlled variable change on the existing compiled StrategyTune research script. It is a sensitivity check, not a new production preset.

## Frozen experiment definition

- Strategy: `Midas Gold 4R Entry Exit Decomposition Research`, StrategyTune script ID `fdeqj1vi40uk10zocu37sdo6`, compiled version 6.
- Instrument/provider/timeframe: Gold / IC Markets / M15 (quote-driven CFD data).
- Window: 2025-01-01 00:00 UTC through 2025-04-01 00:00 UTC (same inclusive/exclusive bounds sent to both runs).
- Starting balance/account currency: USD 1,500.
- Baseline: script defaults, including `fixedExitRR=4.0`, `beTriggerRR=0.20`, `beTriggerRRLong=0.20`, `beTriggerRRShort=0.20`, `beLockRRLong=0.15`, `beLockRRShort=0.15`.
- Candidate: identical inputs except all three break-even trigger inputs were set to 0.25R; both lock inputs remained 0.15R.
- Runs: baseline `2006cfc8-02cb-4e9b-b7e6-dceff23df69b`; candidate `61226a3e-0c67-44d3-b21d-ea02b1b5039e`.
- Both completed without a StrategyTune warning; each had 177 closed trade rows and 0 open positions at end.

## Completed-position aggregation

The saved-session trade rows were fetched and grouped by `openingFillId`. Each run contained 177 rows, 177 distinct opening fill IDs, and exactly one row per opening fill. Therefore the position-level counts below are supported by the returned session data; they are not inferred from partial-close rows.

| Metric | 0.20R baseline | 0.25R candidate | Candidate delta |
|---|---:|---:|---:|
| Completed positions | 177 | 177 | 0 |
| Wins | 137 | 133 | -4 |
| Losses | 40 | 44 | +4 |
| Breakeven | 0 | 0 | 0 |
| Position win rate | 77.40% | 75.14% | -2.26 pp |
| Net simulated P&L | -$13.10 | -$14.40 | -$1.30 |
| Peak equity | $1,502.43 | $1,503.02 | +$0.59 |
| Final balance | $1,486.90 | $1,485.60 | -$1.30 |
| Maximum drawdown | $16.34 | $18.11 | +$1.77 |

### Direction split

| Side | Baseline positions / wins / losses | Baseline net P&L | Candidate positions / wins / losses | Candidate net P&L |
|---|---:|---:|---:|---:|
| BUY / Long | 127 / 100 / 27 | -$5.53 | 127 / 97 / 30 | -$6.99 |
| SELL / Short | 50 / 37 / 13 | -$7.57 | 50 / 36 / 14 | -$7.41 |

The candidate reduced win rate on both sides. Its $0.16 improvement in short-side P&L was overwhelmed by a $1.46 deterioration on longs. Overall P&L and drawdown both worsened, with no trade-frequency benefit.

## Interpretation and limits

- The 0.25R trigger is rejected on this matched window. It is not a robust improvement and does not justify another optimization around this value.
- The 0.20R baseline also lost money in this window. Retaining it means only that the tested change was worse, not that the baseline is profitable or production-qualified.
- StrategyTune's recorded bid/ask stream supplies spread-aware fills, but the platform does not model broker commission, swap or slippage. Net P&L here is not cost-complete.
- The instrument is quote-driven CFD data (`hasTrades=false`); quote updates must not be described as exchange traded volume.
- These are StrategyTune proxy positions, not native EA positions. This does not validate the EA's structural target selection, broker contract sizing, MT5 stop/partial-close behavior, bridge integration, or broker execution.
- The test window is historical sensitivity evidence, not an untouched chronological holdout: prior Midas research has used 2025 data. It must not be labelled OOS validation.
- Neither setting meets the 87% win-rate objective in this sample. No realised-R distribution or 4.0R realised payoff is established by this test.

## Reproducibility and platform state

- StrategyTune run IDs and exact inputs are recorded above. The result objects reported no warnings and zero open positions at completion.
- StrategyTune account usage after the two runs: 479 / 600 seconds of the daily free compute allowance; 121 seconds remained at the returned snapshot. No additional cloud run was launched in this session.
- LONA read-only account check: Free tier, 0 spendable credits, 0 free optimizations. No LONA backtest or optimization was attempted.
- Native MT5 Strategy Tester, MetaEditor compiler, broker demo and broker-statement reconciliation were not available/executed in this session.

## Next experiment

Do not sweep more break-even trigger values. First obtain a cost-complete native MT5 paired baseline/candidate export for the EA's current approved source and inputs. If that cannot be run, next StrategyTune research should isolate one already-defined exit-management interaction on a predeclared untouched window, only after confirming the window was not used in candidate selection.
