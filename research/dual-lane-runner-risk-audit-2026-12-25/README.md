# Dual-Lane Asymmetric Runner — Risk Audit and Next Validation Plan

Date: 2026-12-25  
Scope: research only; no production EA behavior, inputs, sizing, or live preset changes.

## Decision

Keep the Dual-Lane Asymmetric Runner as a separate research family. Do not merge it into the 4R/87% candidate and do not promote it to live trading. Its asymmetric payoff profile is worth preserving, but the evidence shows regime sensitivity, severe losing streaks, and an unresolved proxy-to-EA parameter mismatch.

## Reconciled evidence

The source report is `backend/source/docs/PROFITABILITY_ASYMMETRY_RESEARCH_FINDINGS_2026-10-13.md`. It identifies StrategyTune script `m10am23hi9v3zlt51oaskrja`, version 7, Gold M15, IC Markets recorded bid/ask data, USD 10,000 starting balance.

| Window | Candidate closed positions | Win rate | Realized P&L | Profit factor | Max consecutive losses |
|---|---:|---:|---:|---:|---:|
| 2025-01-01 to 2025-03-01 (development) | 170 | 32.9% | -$42.67 | 0.967 | 18 |
| 2026-05-01 to 2026-07-01 (inspected holdout) | 176 | 39.8% | +$423.21 | 1.360 | 14 |
| 2026-07-01 to 2026-09-01 (second inspected holdout) | 200 | 26.5% | -$454.76 | 0.692 | 18 |

The +$423.21 result spans two months, equivalent to a historical average of approximately $211.61/month for that window. This is not a recurring monthly-income estimate and does not establish a $160/month expectation. The 32.9% result is the 2025 development window and was loss-making. Do not conflate these windows.

The candidate's TP1/TP2/runner parameters in the StrategyTune proxy were 2.2R / 2.5R / 2.2R minimum runner RR, with 50% / 20% partial fractions. These increased average winner/loser ratio to approximately 1.9–2.1, but did not produce robust positive expectancy. A strict-lane July–August diagnostic returned +$24.95 over only 19 completed positions at 31.6% win rate; its sample is too small to override the broader negative results.

## Critical validity limitations

1. StrategyTune does not model commission or slippage; swaps are also absent from this proxy. Reported P&L is not cost-complete net P&L.
2. The proxy's `tp1RR` is a realized partial-exit trigger. In the MT5 EA, `InpMinRiskReward` is a setup-validation floor, while `InpPartialAtR` is the live partial-close trigger. The earlier proxy did not faithfully reproduce the simultaneous EA input changes.
3. Custom position accounting reported `accountingValid=false`; the report reconstructed completed opening-fill groups from saved trade rows, combining partial closes and excluding open remainders.
4. One later strict-lane month had adverse stop overshoots and clustered same-direction losses. A stop price is not a guaranteed fill price across quote gaps.
5. The first positive holdout is no longer untouched. The subsequent July–September windows are also inspected and cannot be represented as pristine OOS.

## Research hypotheses to test — in order

### A. Preserve the asymmetric payoff, control correlated exposure

- Keep BUY and SELL enabled.
- Limit simultaneous same-direction risk at the portfolio level; aggregate risk by unique position, not partial-close ticket.
- Add an explicit gap/stop-overshoot stress scenario and record requested stop versus actual fill.
- Compare baseline concurrency with a conservative cap, but reject any configuration that merely suppresses most entries.

### B. Separate entry regime from exit regime

- Tag every entry with direction, entry lane, volatility regime, trend/range/transition state, and setup quality as known at entry.
- Test the existing asymmetric runner exits only after entry attribution is stable.
- Evaluate regime-conditioned exit selection against the same-entry baseline; select the exit policy before entry and never retrospectively switch it.
- Keep the 4R fixed/protected candidate as a separate comparator, not as an assumed improvement.

### C. Use chronological, preregistered evaluation

- Freeze parameters before opening any new validation window.
- Use development data only for parameter selection.
- Reserve a later chronological interval as locked OOS; do not inspect or tune against it.
- Report unique completed positions, open/censored positions separately, win rate, average net winner/loser in R and cash, expectancy, profit factor, maximum equity drawdown, maximum consecutive losses, trade frequency, BUY/SELL, lane, and regime splits.
- Compare against the baseline on identical data, broker settings, starting balance, risk, and execution assumptions.

## Acceptance gates

No promotion unless all are met:

- Positive cost-complete net expectancy after spread, commission, swap, fees, and conservative measured slippage.
- Profit factor materially above 1 after costs, with positive locked chronological OOS.
- Drawdown and maximum losing streak fit the predeclared risk budget.
- No accounting mismatches; partial closes reconcile to one unique position.
- Adequate sample size across more than one regime and both directions.
- Native MT5 real-tick test of the actual compiled EA, followed by demo forward test and broker-statement reconciliation.

## Tool availability at this checkpoint

- StrategyTune research was already near its daily compute allowance in the current work session; no additional cloud run is launched in this checkpoint.
- LONA Free account reports 0 spendable credits and 0 free optimization credits. Its source dry-run is not a performance backtest.
- StrategyTune and LONA proxy results are not substitutes for the native MT5 tester.

## Reproducibility

Primary StrategyTune runs:
- Development baseline: `5361edfe-00fd-449e-b8c6-74856e5d5d60`
- Development asymmetric candidate: `6a022901-7aad-46ea-b5fe-71c594abc220`
- First inspected holdout baseline: `40287737-b775-4cd3-be05-36fb7830719a`
- First inspected holdout candidate: `6fa2ee8b-063a-4173-ba0f-aa99242b4ec8`
- Second inspected holdout baseline: `db4160ad-f930-4d2c-ab7f-4a98df55b02d`
- Second inspected holdout candidate: `6477849d-326a-49e1-b5fe-71c594abc220`
- Strict-lane July–August asymmetric diagnostic: `093dfbc5-9f75-4910-8677-228b5cb3af2f`

This document records a research decision and validation plan only. It does not claim a production-ready strategy, 34%/39.8% as a stable win rate, or $160/month recurring profit.
