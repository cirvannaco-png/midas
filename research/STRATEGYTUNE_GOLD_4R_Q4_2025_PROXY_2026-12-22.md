# Gold 4R Q4 2025 research proxy — 2026-12-22

## Status and evidence boundary

**Supplementary StrategyTune research only. Not a native MT5 Strategy Tester replication, not production-EA parity, and not a promotion result.** The run uses the saved research strategy below, not the compiled Midas EA.

The configured final target was 4.0R. Exit Model 4 retains the 4R final target but also uses direction-specific break-even and ATR trailing management. Therefore this is **not** a pure fixed-TP-only experiment. A strict fixed-exit replication and matched baseline are still required.

## Reproduction

- Platform: StrategyTune cloud research run
- Strategy: `Midas Gold 4R Entry Exit Decomposition Research`
- Script ID: `fdeqj1vi40uk10zocu37sdo6`
- Compiled script version: `6`
- Run ID: `b0be897f-dd45-48d7-9bf2-f169ad7a3a52`
- Instrument/provider: Gold / IC Markets (`Gold`, `icmarkets`)
- Interval: M15
- Period: [2025-10-01T00:00:00Z, 2026-01-01T00:00:00Z)
- Starting balance: USD 1,500
- Account currency: USD
- Inputs explicitly fixed: `rewardRisk=4`, `fixedExitRR=4`, `exitModel=4`, `enableLongs=true`, `enableShorts=true`
- Research run: `save_session=false` (no saved trade table)
- StrategyTune result status: success; no incomplete-run warning was returned.

## Observed results

| Metric | Result |
|---|---:|
| Engine wins / losses | 34 / 7 |
| Engine closed trades | 41 |
| Engine win rate | 82.93% |
| Net simulated P&L | +USD 8.49 |
| Starting / final balance | USD 1,500 / USD 1,508.49 |
| Peak equity | USD 1,514.25 |
| Maximum reported drawdown | USD 5.76 |
| Entry-map records | 41 |
| Entry-map integrity | valid |
| Open lots at end | 0 |
| Entry records reaching 4R favourable excursion | 11 / 41 |
| Mean entry-horizon MFE | 3.136R |
| Mean entry-horizon MAE | 3.262R |
| Long / short entry records | 31 / 10 |

The engine win rate is not promoted as an audited unique-position win rate. The research run was not saved as a session, so the per-fill close rows could not be independently grouped and reconciled here. Entry-map integrity validates telemetry structure, not broker-position cashflow reconciliation.

## Interpretation

- The observed engine win rate is 4.07 percentage points below the 87% objective.
- The 41 entry records are a frequency observation for this run only. No matched same-script baseline was run in this experiment, so preservation of trade frequency is **not proven**.
- Eleven entries reached 4R favourable excursion; this is not the number of positions that realized +4R.
- StrategyTune models recorded bid/ask but does not model broker commission, swap, or slippage. The P&L and drawdown are not cost-complete.
- The 4R target configuration does not imply 4R realized net R. Immutable entry-time target and initial-risk metadata must be reconciled against each completed native position.

## Required next evidence

1. Run the exact frozen 4R candidate and a matched baseline on the same Gold M15 Q4 2025 native MT5 real-tick dataset, with identical balance, leverage, risk, symbol settings, and broker context.
2. Use a genuinely fixed 4R exit variant for the fixed-target replication; isolate break-even/trailing as separate ablations.
3. Export the actual `.set`, HTML tester report, deals CSV, open-position CSV, metadata JSON, and matching outcome CSV for each run.
4. Verify dataset SHA-256, tester run identity, broker UTC offset, history completeness, and full deal-cashflow coverage.
5. Group partial fills/closes by stable MT5 position identifier; calculate unique-position wins and realized net R separately from immutable planned R.
6. Compare completed-position count, win rate, expectancy, profit factor, drawdown, BUY/SELL results, and cost stress. Reject any candidate that improves win rate by suppressing trade frequency without a defensible improvement in net expectancy.

**Disposition: research-only. 87% unique-position win rate and non-decreasing frequency are not demonstrated. No live or mainline promotion.**
