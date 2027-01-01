# StrategyTune Entry-Map v7 Repair and Validation — 2027-01-01

## Scope

Repair the StrategyTune Midas research export and make the repository reconciler understand the current compact v7 schema while retaining v1 and v6 compatibility. This is a research-pipeline correction, not an EA execution or strategy-parameter promotion.

## Root cause

The StrategyTune script generated compact entry-attribution chunks but its export loop was empty. As a result, run summaries could report entry records while omitting the `entryMap0...` custom-stat fields required by the independent reconciler.

A second design issue emerged during the repair: the original v6 records carried 14 fields, which generated too many custom-stat chunks for longer periods and risked exhausting StrategyTune's 100-key custom-stat budget.

## Repair

- StrategyTune research script `Midas 4.2R OOS MFE Attribution Research` saved and compiled as version 6.
- Export every map chunk through `ctx.stats.custom.set("entryMap" + i, mapChunks[i])`.
- Export chunk count, overflow state, session-row authority, and integrity state.
- Compact the v7 entry record to seven fields: lot ID / openingFillId, UTC-second timestamp, side, native-precision entry price, requested balance-risk budget, strategy family, and regime.
- Cap map chunks at 65 so the export stays within StrategyTune's 100 custom-stat-key limit, including the other diagnostics.
- Extend `strategytune_position_ledger.py` to parse v1, v6, and v7 schemas.
- For v6/v7, join by exact lot ID / session `openingFillId` and independently verify side, UTC-second timestamp, and entry price. No timestamp/price fallback is permitted for those versions.
- Fail closed on missing chunks, overflow, malformed records, duplicate lot IDs, invalid integrity flag, or identity mismatch.
- Label v6/v7 R-multiples as requested balance-risk-budget proxies, not broker-calculated realized stop risk.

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

- `entryMapVersion=7` and `entryMapIntegrityValid=true`.
- 55 records exported in 9 chunks and 55 saved session rows returned.
- 55 unique lot IDs; 0 unmatched or identity-mismatched rows.
- Saved session rows reported `hasMore=false`.
- Sum of closed-row P&L: USD 18.87; StrategyTune engine P&L: USD 18.87.
- Closed-row count: 55; engine closed-row count: 55.
- No map overflow; all 55 records fit within the custom-stat budget.

### 4.2R interpretation

The 96-bar exit-independent excursion observer recorded 12 of 52 completed entries reaching at least 4.2R MFE (23.08%); three observations were censored. This is maximum favourable excursion, not realized return. It does not demonstrate a 4.2R average winner or payoff.

The run's 83.64% win rate is below the 87% ambition. Its profit factor of 1.195 and payoff ratio of 0.234 show why win rate alone is inadequate: average losses were materially larger than average wins.

## Six-month H1 reconciliation

The same v7 script was run over 2026-01-01 through 2026-06-30 UTC.

- 318 entry records exported in 52 chunks; `entryMapIntegrityValid=true`; no overflow.
- 318 unique lot IDs matched 318 saved session rows by exact identity; zero mismatches.
- `hasMore=false`; 318 closed rows matched the engine's 318 closed-row count.
- Saved-row P&L USD 36.88 exactly matched engine P&L USD 36.88.
- 266 wins / 52 losses; 83.65% closed-row win rate; max drawdown USD 70.10.
- Profit factor 1.079; average win USD 1.89; average loss -USD 8.96; payoff ratio 0.211.
- The 96-bar observer recorded 64/313 completed entries reaching 4.2R MFE (20.45%), with five censored. This remains excursion telemetry, not realized payoff.

## H2 attempt — explicitly incomplete

The 2026-07-01 through 2026-12-28 run reached StrategyTune's 1,000 trade-operation cap and stopped early at 2026-12-21 12:45:00 UTC. It recorded 325 closed rows, one open position, and a partial-run P&L of -USD 79.06. These are not full-period H2 statistics and must not be compared as if the requested H2 range completed. The run returned an explicit incomplete-result warning; no full-H2 conclusion is claimed.

## Limitations and release gates

- StrategyTune does not model commissions, swaps, or slippage. The reported P&L and PF are platform proxies, not net live-trading results.
- The v6/v7 R-multiple denominator is the strategy's requested balance-risk budget; it is not a broker-side realized risk calculation.
- This one-month diagnostic does not establish chronological out-of-sample robustness and must not be used to promote parameters.
- No native MT5 Strategy Tester run or live/demo execution approval is claimed.
- LONA currently reports zero available credits, so no new LONA backtest/optimization was possible.
- Existing EA small-account defaults remain high-risk and must be reviewed separately before any forward or live use.

## Acceptance criteria for this repair

- Fresh run emits all map chunks and sets the integrity flag true.
- Independent saved-session reconciliation matches every position by lot identity.
- P&L and closed-row counts reconcile to StrategyTune engine totals.
- Regression tests cover v1 compatibility, v6/v7 exact-ID joins, partial exits, open positions, mismatched identities, overflow, and false integrity.
