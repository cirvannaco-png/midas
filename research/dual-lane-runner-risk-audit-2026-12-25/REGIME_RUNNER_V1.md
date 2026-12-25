# Midas Asymmetric Regime Runner — Research v1 build

Date: 2026-12-25  
StrategyTune script: `dvhy2r16ofzokddxw5unfcnd`  
Compiled version: 2  
Source family: `MT2 Dual-Lane Asymmetric Runner Lab v1`, version 7  
Status: research candidate only; no native MQL5 port or production change.

## Architecture

- Keeps the original Dual-Lane script unchanged.
- Uses the existing strict SMC chain and continuation fallback.
- Disables single-swing and micro-momentum fallbacks by default, based on prior lane ablation evidence.
- Keeps both BUY and SELL available.
- Adds a simple entry-time regime classifier: 20/50-bar mean alignment, close alignment, and minimum MA separation expressed in ATR.
- Trend regime selects TP1 2.2R / TP2 2.5R with 1.5 ATR runner trail.
- Range/transition regime selects TP1 0.5R / TP2 1.5R with 1.8 ATR runner trail. This is explicitly a separate adaptive-exit hypothesis and does NOT satisfy the main EA's fixed 4.0R planned-final-target requirement; it must not be promoted as the 4R candidate.
- The regime and selected targets are written to custom diagnostics at entry.
- Reduces default risk from 0.25% to 0.15%, portfolio open-risk ceiling from 2.25% to 1.0%, max concurrent lots from 9 to 4, and opportunity risk budget from 0.5% to 0.25%.

## First validation run — completed, rejected

- Instrument: IC Markets Gold / USD, M15.
- Window: 2026-05-01 through 2026-09-01.
- Starting balance: USD 10,000.
- Run ID: `a17350c4-00c5-49e6-be9f-a1ac8b31c949`.
- Status: success; 64.434 seconds compute.
- Engine result: 421 closed trade records, 241 wins, 180 losses, total P&L -$290.95, final equity $9,708.02, maximum drawdown $334.86.
- Custom telemetry: 274 entries placed; 228 continuation entries; 46 strict entries; one position remained open at the end.
- Accounting validity: `accountingValid=false`; custom captured closed P&L -$107.48 versus engine aggregate P&L -$290.95, a $183.47 discrepancy; 16 unmatched close records. The custom position counters are explicitly non-authoritative.
- Decision: reject this adaptive-exit candidate on the tested window. Do not quote 241/421 as a validated unique-position win rate because trade-record grouping and accounting are invalid. The aggregate loss is sufficient to rule out promotion.

## Parameter-objective conflict

The range/transition target overrides of 0.5R / 1.5R conflict with the main Midas requirement of a planned final target of at least 4.0R. Keep this variant isolated. A future adaptive-exit experiment must preserve immutable 4.0R planned-target metadata and vary only partial protection/trailing behavior, with realized R measured separately.

## Follow-up blocked by compute quota

A matched-window StrategyTune baseline run using script `pba4hmcum9w0i62mnnxmjtbo` was attempted on the same Gold M15 dates and USD 10,000 balance, but the platform refused it: daily compute had reached 652/600 seconds. Quota resets at 2026-12-26 00:00 UTC. No baseline comparison result exists yet.

## LONA validation

- Retrieved saved LONA strategy `42ad8f6b-56f6-48e0-9654-103acf4ab5e5`, “Midas Touch 2 — 4.0R Anti-Chase Entry Research”.
- LONA source dry-run completed successfully with no stderr/error.
- LONA account is Free with 0 spendable credits and 0 free optimizations; no LONA performance backtest could be submitted.
- Dry-run success validates source execution only, not profitability or trade behavior.

## Interpretation limits

StrategyTune does not model commission or slippage; LONA dry-run has no performance metrics. Neither result is cost-complete. Native MT5 real-tick testing with broker costs remains mandatory. Do not promote or merge the StrategyTune script into the EA without parameter parity, valid unique-position accounting, cost-complete validation, and locked chronological OOS.
