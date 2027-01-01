# Midas Risk and Calibration Review — 2027-01-01

## Status

Research-only evidence captured from StrategyTune on 2027-01-01. This note does not promote any parameter to the canonical EA and does not authorize live trading.

Instrument/data: Gold, IC Markets, M15, USD-denominated proxy account. Research script: `Midas 4.2R OOS MFE Attribution Research`.

## Matched H1 2026 proxy comparison

Both runs covered 2026-01-01 through 2026-06-30 and completed without the 1,000 trade-action cap.

| Metric | Baseline | Friday guard candidate |
|---|---:|---:|
| Closed trades | 318 | 303 |
| Wins / losses | 266 / 52 | 249 / 54 |
| Close-row win rate | 83.65% | 82.18% |
| Net proxy P&L | +$36.88 | +$1.20 |
| Max drawdown (reported account currency) | $70.10 | $78.11 |
| Trade actions | 941 | 888 |
| Open positions at end | 0 | 0 |

The Friday guard candidate was submitted with `avoidWeekendExposure=true` and `fridayCutoffHourUTC=17`. It reduced trade count by 15 but did not improve net P&L or reported drawdown in this matched H1 sample. Therefore, the guard is **not validated as a performance improvement**. This does not establish that weekend controls are unnecessary: risk-control policy must be tested for gap-tail reduction and must not be judged on P&L alone.

## 4.2R attribution observations

The completed H1 baseline reported 318 engine-closed trade rows and 313 completed entry-map records (five censored). Of the 313 completed entries:

- 210 reached +1R MFE (67.1%).
- 157 reached +2R MFE (50.2%).
- 110 reached +3R MFE (35.1%).
- 66 reached +4R MFE (21.1%).
- 64 reached +4.2R MFE (20.4%).

Average recorded MFE was 2.882R and average MAE was 2.040R. These are excursion/attribution statistics, **not realized average win R** and not evidence that the strategy realizes 4.2R winners. The run explicitly reported `entryMapIntegrityValid=false`; the attribution dataset must be repaired before it is used to promote exit logic or assert position-level outcomes.

## Incomplete validation runs

The full-year baseline and H2 baseline/guard proxy runs hit the StrategyTune 1,000 trade-action limit. They are incomplete and must not be represented as full-period performance. Their partial statistics are excluded from the matched H1 comparison above.

## Engineering decisions

1. Do not promote the Friday cutoff as a proven expectancy improvement. Preserve weekend gap protection as a separate safety-policy candidate; validate Friday close/flatten behavior, broker timezone/DST handling, pending-order cancellation, and gap overshoot distributions in native MT5.
2. Do not let calibration influence entry decisions or multi-leg allocation until calibration records are timestamped and scoped by symbol, strategy, regime, model/weight/feature versions, and the sample is strictly prior/out-of-sample. Require uncertainty bounds and proper scoring (Brier score/calibration curve); otherwise fail closed to single-leg allocation.
3. The existing calibration implementation persists only aggregate confidence buckets (wins/losses/scratches). It does not preserve per-outcome timestamps or model/weight/regime provenance. This is insufficient for leakage-resistant temporal validation.
4. Repair entry-map integrity and aggregate outcomes by stable position identity, not partial close rows. Include commission, swap, spread and slippage in realized net R.
5. Native MT5 Strategy Tester with real ticks, verified broker UTC offset, commissions, swaps and slippage stress remains a release gate. StrategyTune is a proxy, not MT5 execution parity.
6. Review the 20% non-Gold small-account risk default as a material capital-risk issue before any forward/live use. Keep live trading disabled until demo and risk-policy gates pass.

## Next validation sequence

- Repair the research script's entry-map integrity and position-level outcome join.
- Rerun H1 baseline/guard with explicit tail-risk metrics: weekend-held exposure, Friday close slippage, stop overshoot in R, and worst adverse gap.
- Split H2 into smaller windows or reduce trade-action frequency in the research harness so each run completes; never stitch partial samples without an auditable boundary.
- Implement versioned calibration as telemetry first. Keep its output disconnected from multi-leg sizing until locked chronological OOS validation passes.
- Run the native EA's weekend/risk policy tests and source-consistency/MetaEditor workflows before proposing any production promotion.

## Decision

No profitability claim, 87% win-rate claim, 4.2R realized-payoff claim, or live-trading approval is made by this report. H1 proxy evidence shows positive baseline P&L but a weaker Friday-guard variant; calibration integrity is currently false. The next code change must target data integrity and risk-policy correctness, not tune parameters to fit these partial results.
