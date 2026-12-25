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
- Range/transition regime selects TP1 0.5R / TP2 1.5R with 1.8 ATR runner trail.
- The regime and selected targets are written to custom diagnostics at entry.
- Reduces default risk from 0.25% to 0.15%, portfolio open-risk ceiling from 2.25% to 1.0%, max concurrent lots from 9 to 4, and opportunity risk budget from 0.5% to 0.25%.

## First validation run

- Instrument: IC Markets Gold / USD, M15.
- Window: 2026-05-01 through 2026-09-01.
- Starting balance: USD 10,000.
- Run ID: `a17350c4-00c5-49e6-be9f-a1ac8b31c949`.
- At report update time: still running; no performance conclusion is available.
- StrategyTune daily compute reached 588/600 seconds, reset 2026-12-26 00:00 UTC. Do not launch additional compute-heavy tests until reset.

## Interpretation limits

This is a hypothesis test, not an established improvement. The simple MA/ATR classifier is intentionally transparent and should be evaluated against the original fixed-exit candidate on the same windows. StrategyTune has no commission or slippage model; native MT5 real-tick testing with broker costs remains mandatory. Do not promote or merge the StrategyTune script into the EA without parameter parity, cost-complete validation, and locked chronological OOS.
