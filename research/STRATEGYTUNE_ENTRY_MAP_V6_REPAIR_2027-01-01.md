# StrategyTune Entry-Map v6 Repair and Validation — 2027-01-01

## Scope

Repair the StrategyTune Midas research export and make the repository reconciler understand the v6 entry-map schema. This is a research-pipeline correction, not an EA execution or strategy-parameter promotion.

## Root cause

The StrategyTune script generated compact entry-attribution chunks but its export loop was empty. As a result, the run summary could report entry records while omitting the `entryMap0...` custom-stat fields required by the independent reconciler.

The v6 schema also differs from the repository's original v1 parser:
- v6 records carry the StrategyTune lot ID / session `openingFillId`.
- Entry timestamps are UTC seconds, while saved session rows expose milliseconds.
- The v6 risk field is the requested balance-risk budget, not a broker-calculated realized stop-risk amount.

## Repair

- StrategyTune research script `Midas 4.2R OOS MFE Attribution Research` saved and compiled as version 4.
- Export every map chunk through `ctx.stats.custom.set("entryMap" + i, mapChunks[i])`.
- Export chunk count, overflow state, session-row authority, and integrity state.
- Include the requested balance-risk budget in each v6 record and validate entry-price precision independently.
- Extend `strategytune_position_ledger.py` to parse both v1 and v6 records.
- For v6, join by exact `openingFillId`/lot ID and independently verify side, UTC-second timestamp, and entry price. No timestamp/price fallback is permitted for v6.
- Fail closed on missing chunks, overflow, malformed records, duplicate lot IDs, invalid integrity flag, or identity mismatch.
- Label v6 R-multiples as a requested balance-risk-budget proxy, not broker-calculated realized stop risk.

## Fresh StrategyTune validation

| Field | Result |
|---|---:|
| Instrument / provider / timeframe | Gold / IC Markets / M15 |
| Period | 2026-01-01 through 2026-01-31 UTC |
| Starting balance | USD 10,000 |
| Closed trade rows / positions | 55 / 55 |
| Wins / losses | 46 / 9 |
| Closed-row win rate | 83.64% |
| StrategyTune net P&L | +USD 18.87 |
| Reported max drawdown | USD 65.53 |
| Profit factor | 1.195 |
| Average win / average loss | +USD 2.51 / -USD 10.74 |
| Average-win / average-loss payoff ratio | 0.234 |
| Trade actions | 169 |
| Open positions at end | 0 |

### Attribution integrity

- `entryMapIntegrityValid=true`.
- 55 records exported and 55 saved session rows returned.
- 55 unique lot IDs; 0 unmatched or identity-mismatched rows.
- Saved session rows reported `hasMore=false`.
- Sum of closed-row P&L: USD 18.87; StrategyTune engine P&L: USD 18.87.
- Closed-row count: 55; engine closed-row count: 55.

### 4.2R interpretation

The 96-bar exit-independent excursion observer recorded 12 of 52 completed entries reaching at least 4.2R MFE (23.08%); three observations were censored. This is maximum favourable excursion, not realized return. It does not demonstrate a 4.2R average winner or payoff.

The run's 83.64% win rate is below the 87% ambition. Its profit factor of 1.195 and payoff ratio of 0.234 show why win rate alone is inadequate: average losses were materially larger than average wins.

## Limitations and release gates

- StrategyTune does not model commissions, swaps, or slippage. The reported P&L and PF are platform proxies, not net live-trading results.
- The v6 R-multiple denominator is the strategy's requested balance-risk budget; it is not a broker-side realized risk calculation.
- This one-month diagnostic does not establish chronological out-of-sample robustness and must not be used to promote parameters.
- No native MT5 Strategy Tester run or live/demo execution approval is claimed.
- LONA currently reports zero available credits, so no new LONA backtest/optimization was possible.
- Existing EA small-account defaults remain high-risk and must be reviewed separately before any forward or live use.

## Acceptance criteria for this repair

- Fresh run emits all map chunks and sets the integrity flag true.
- Independent saved-session reconciliation matches every position by lot identity.
- P&L and closed-row counts reconcile to StrategyTune engine totals.
- Regression tests cover v1 compatibility, v6 exact-ID joins, partial exits, open positions, mismatched identities, overflow, and false integrity.
