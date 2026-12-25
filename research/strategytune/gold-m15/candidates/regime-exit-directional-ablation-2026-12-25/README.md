# Midas Gold M15 — regime, exit and directional ablation

Date: 2026-12-25

## Scope and safety

Exploratory StrategyTune research. No production MQL5 source, risk engine, broker adapter, live preset or main-branch file was changed. No live trading is authorized by these results.

- Original StrategyTune script: `fdeqj1vi40uk10zocu37sdo6`, version 6.
- Research-only duplicate: `pba4hmcum9w0i62mnnxmjtbo`, version 2, named **Midas 4R Directional Quality-Floor Research**.
- The duplicate adds independent `fallbackQualityFloorLong` and `fallbackQualityFloorShort` inputs. Both default to 48, preserving the original behavior. The original script was not modified.
- Gold / IC Markets / M15; USD 1,500 starting balance; planned target 4R.
- StrategyTune fills use recorded bid/ask but there is no commission or slippage model. All P&L here is pre-commission and pre-slippage.
- Date windows are exploratory, not pristine holdouts. The 2026 period had prior research exposure.
- All StrategyTune results are simulation evidence, not native MT5 parity or a guarantee of future performance.

## Key finding: exits dominate the trade-off

The existing exit model 4 uses a 0.20R break-even trigger and a 0.15R lock, with directional trailing. It produced high win rates in the 2026 research window but low realized payoff per winning position.

A fixed-target exit model 0, which leaves the initial protective stop in place and does not move it to break-even or trail, increased realized P&L in two selected windows but materially increased drawdown and failed badly in adjacent 2025 quarters.

| Window | Exit model 4 | Fixed 4R exit model 0 |
|---|---:|---:|
| 2025 Q1 | -$12.57; 177 closes; 77.4% win rate; $17.58 max DD | +$43.22; 158 closes; 34.2% win rate; $32.82 max DD |
| 2025 Q2 | -$3.45; 108 closes; 83.3% win rate; $11.56 max DD | -$18.32; 100 closes; 19.0% win rate; $48.50 max DD |
| 2025 Q3 | -$9.46; 159 closes; 79.2% win rate; $14.63 max DD | -$27.89; 142 closes; 27.5% win rate; $50.49 max DD |
| 2026-01-01 to 2026-12-20 | +$27.79; 105 closes; 89.5% win rate; $6.33 max DD (best earlier model-4 candidate) | +$20.59; 102 closes; 25.5% win rate; $32.69 max DD |

The fixed-target exit is not a general improvement. It is a regime-sensitive alternative with large equity swings. Do not replace model 4 globally with model 0.

Run IDs:
- 2025 Q1 model 4: `0da5a761-2ac4-4028-ba5d-5c6381d9c999`
- 2025 Q1 model 0: `0e9e93fc-51f2-4983-a759-998b0da25634`
- 2025 Q2 model 0: `bf48ce3d-4b6b-4191-8576-3d40f90802a3`
- 2025 Q3 model 0: `f997d8ce-43c4-4e99-89d9-2b8c6fa13c4b`
- 2026 model 0: `63fd8a8f-ed12-4e99-876a-2464ce811101`

## Directional decomposition

The fixed-target exit's profitable direction reversed across windows:

| Window | Long net P&L | Short net P&L | Interpretation |
|---|---:|---:|---|
| 2025 Q1, model 0 | +$58.47 | -$16.48 | Longs carried the positive result |
| 2026, model 0 | -$21.28 | +$42.61 | Shorts carried the positive result |

The directional groups above are reconstructed by unique opening fill from saved session trade rows; Q1 had one open long at the end and 2026 had one open short. These are not separate continuously compounded accounts.

This is strong evidence against a static BUY-only or SELL-only production policy. Both sides should remain available, but the strategy needs better market-regime/side selection and a payoff model that does not collapse winners into tiny locked profits.

Saved session records:
- Q1 model 0: `sz5w7l27yq9jlj9nov0kdpif`
- 2026 model 0: `juw8c7qzi7ul3ghyu1u0jue9`

## Long quality floor ablation

A long-only experiment raised the continuation quality floor from 48 to 62 while preserving the 4R planned target and model-4 exits.

| Window | Floor 48 | Floor 62 |
|---|---:|---:|
| 2025 Q1 | -$4.85; 128 positions | -$2.93; 121 positions |
| 2025 Q2 | +$3.02; 65 positions | +$3.63; 59 positions |
| 2025 Q3 | -$2.47; 100 positions | -$1.65; 99 positions |
| 2026 | +$6.65; 53 positions | +$0.53; 43 positions |

The stricter long floor modestly improved the three 2025 windows but damaged the 2026 result. It is not a stable global setting and does not meet the required profitability evidence.

Run IDs, floor 62:
- 2025 Q1: `7924b639-f502-4574-ba6d-93c78809e790`
- 2025 Q2: `3b21c67e-c459-4e80-9311-17403474d55e`
- 2025 Q3: `7335a4bd-4eee-438f-8c57-1d29a405580c`
- 2026: `118460e2-fda2-4778-8c43-1b93fa194860`

The duplicated research script now supports separate directional quality floors, but this feature has not been ported to native MQL5.

## Two-sided directional-floor tests

On 2025 Q2–Q3 combined, using model 4:
- Long floor 62 / short floor 48: 258 positions, 210 wins, 48 losses, -$10.25 net, $21.74 max DD.
- Long floor 48 / short floor 62: 260 positions, 210 wins, 50 losses, -$12.50 net, $23.51 max DD.

Neither configuration was profitable. Both reports returned `entryMapIntegrityValid=false`, so the custom entry-lineage export is incomplete for these larger samples; aggregate engine statistics remain available, but do not use the entry map for trade-level attribution.

Run IDs:
- Long 62 / short 48: `1483631f-61f4-47f6-bdd5-4d81b7d5b190`
- Long 48 / short 62: `ee0a8bf2-605b-4bf3-a7d9-bfe25607ad1f`

A subsequent 2026 two-sided directional-floor research run was submitted but its run ID could not be retrieved by the status/result tools. It is excluded from all conclusions.

## Additional diagnostics and rejected variants

- Model 4 with the short trailing arm raised from 1R to 3R and distance from 1.2 ATR to 2 ATR did not improve short-side P&L across 2025 Q1–Q3: -$8.13, -$6.47, and -$8.86 respectively.
- Raising the common fallback quality floor to 62 under model 0 worsened 2025 Q2 and Q3: -$29.15 and -$23.25.
- Model 3 was worse than model 4 in 2025 Q1: -$15.25.
- A nine-month model-4 test stopped early at StrategyTune's 1,000 trade-operation limit. It is incomplete and must not be treated as a full-period result.
- The single-swing fallback remains rejected from the earlier ablation: it expanded trade count without adding net value and degraded win rate.

## LONA cross-check

The saved LONA strategy `42ad8f6b-56f6-48e0-9654-103acf4ab5e5` is **Midas Touch 2 — 4.0R Anti-Chase Entry Research**, version 1. Its source includes both directional signal paths, 4R target logic, session controls and a research regime gate.

- LONA source dry-run completed with no error or stderr.
- The dry-run uses a fixed 500-bar AAPL daily dataset; it verifies source execution only and is not a Gold performance test.
- The connected LONA account is Free with 0 spendable credits and 0 free optimizations remaining. A full XAUUSD performance backtest or optimization could not be run. No LONA strategy update was saved.

Do not represent LONA's dry-run as strategy validation.

## Engineering decision

1. Keep the current native MQL5 source and production defaults unchanged.
2. Do not promote fixed-target model 0 globally; its drawdown and 2025 Q2/Q3 losses are unacceptable.
3. Do not globally raise the continuation quality floor to 62; the 2026 long result deteriorated.
4. Keep both BUY and SELL enabled in production. Their relative performance changes by period.
5. Retain the side-specific quality-floor fork as research tooling only.
6. The next useful experiment is a genuinely directional regime-conditioned exit/entry model, evaluated on preregistered chronological windows and then independently reproduced in native MT5 with real ticks, broker contract details, commissions, swap, fees, slippage and non-zero execution delay.
7. The MT5 continuation-router acceptance plan remains mandatory. No production promotion until whole-position expectancy is positive after costs, drawdown is acceptable, and the locked holdout plus broker-demo fault/recovery tests pass.

## Compute

StrategyTune reported 527 of 600 daily compute seconds used at the last completed run. Further StrategyTune cloud tests should wait for the 00:00 UTC reset. LONA has no available performance-test credits.
