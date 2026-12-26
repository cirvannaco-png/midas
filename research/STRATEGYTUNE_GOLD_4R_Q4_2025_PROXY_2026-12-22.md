# Gold Q4 2025 4R exit-policy replication — 2026-12-23

## Evidence boundary

**Supplementary StrategyTune research only. This is not a native MT5 Strategy Tester replication, not production-EA parity, and not a promotion result.** The research strategy is not the compiled Midas EA. StrategyTune uses recorded bid/ask ticks but does not model broker commission, swap or slippage.

## Frozen reproduction settings

- Platform: StrategyTune cloud backtests
- Strategy: `Midas Gold 4R Entry Exit Decomposition Research`
- Script ID/version: `fdeqj1vi40uk10zocu37sdo6` / version `6`
- Instrument/provider: Gold / IC Markets (`Gold`, `icmarkets`)
- Interval: M15
- Period: [2025-10-01T00:00:00Z, 2026-01-01T00:00:00Z)
- Starting balance: USD 1,500
- Both BUY and SELL enabled
- Identical strategy version, entry settings, instrument, interval, period and starting balance across all cases
- Each run saved as a session. Unique positions are counted by distinct `openingFillId`, not by close rows.
- Every run completed successfully; no incomplete-run warnings or truncated trades were reported.

## Matched fixed-target baseline and candidate

| Metric | Fixed 3.8R baseline | Fixed 4.0R candidate |
|---|---:|---:|
| Unique positions | 41 | 41 |
| Wins / losses | 11 / 30 | 11 / 30 |
| Unique-position win rate | 26.83% | 26.83% |
| Net simulated P&L | +USD 7.88 | +USD 7.05 |
| Profit factor | 1.211 | 1.189 |
| Mean realized price-normalized R | +0.116R | +0.098R |
| Mean winning R | +3.239R | +3.170R |
| Mean losing R | -1.028R | -1.028R |

This isolates the configured fixed final target (exit model 0) while keeping the entry configuration unchanged. The 4.0R candidate preserves the 41-position frequency, but it does not improve the win rate or net result over 3.8R in this sample.

## Exit-management ablations at a configured 4.0R final target

| Variant | Positions | Wins / losses | Win rate | Net P&L | Profit factor | Mean realized price-normalized R |
|---|---:|---:|---:|---:|---:|---:|
| BE lock (exitModel=3; default 0.2R trigger / 0.15R lock) | 41 | 34 / 7 | 82.93% | +USD 10.53 | 2.184 | +0.185R |
| BE + ATR trailing (exitModel=4) | 41 | 34 / 7 | 82.93% | +USD 8.49 | 1.955 | +0.154R |
| Aggressive BE (0.1R trigger / 0.05R lock) | 40 | 36 / 4 | 90.00% | -USD 1.32 | 0.750 | -0.024R |

Direction split for the BE-lock case:
- BUY: 26 wins / 5 losses across 31 positions (83.87%); +USD 12.33.
- SELL: 8 wins / 2 losses across 10 positions (80.00%); -USD 1.80.

The aggressive-BE variant is rejected. Although its win rate reaches 90%, it reduces the sample from 41 to 40 positions and produces negative P&L with a profit factor below 1. It violates the non-decreasing-frequency requirement and demonstrates why win rate cannot be optimized in isolation.

The BE-lock and BE-plus-trailing cases preserve the 41-position count but reach only 82.93%, below the 87% objective. At 41 positions, at least 36 wins are required to reach 87% (36/41 = 87.80%).

## Planned target versus realized R

The configured final-target input is 4.0R in the candidate runs. That is a planned policy setting, not a claim that positions realized 4R. The StrategyTune session trade rows expose entry price and initial stop, but the research strategy does not persist an immutable entry-time planned target in the session rows; its entry order is initially submitted with the protective stop and the strategy later manages the final target. Therefore the StrategyTune results do **not** independently prove immutable planned_R.

For a transparent supplementary estimate, realized price-normalized R above is each position's simulated P&L divided by its initial stop-distance price risk times matched quantity. It is not broker-net R and must not be substituted for the native ledger's `realized_net_R`. The native Midas tester export and analyzer separately capture planned target price / initial risk at entry and calculate planned_R separately from realized_net_R after profit, commission, swap and fee cashflows; incomplete or conflicting metadata fails closed.

## Saved StrategyTune records

| Variant | Run ID | Saved record ID |
|---|---|---|
| Fixed 4.0R | `fc93d78e-9a36-40e4-b894-aad7a6450ea2` | `k8dtpb1k3amdv0rnulyr4qx4` |
| Fixed 3.8R | `e2e533aa-c62d-430c-a520-3df9ec56db58` | `pyuivh3dqszw75l8dakex4ia` |
| 4.0R + BE lock | `cfea0c1f-5930-4ee4-be34-b8a2375ad633` | `xcaexp3qmsfahwz1jsfawwma` |
| 4.0R + BE + ATR trail | `f0a407b6-71ce-411a-ad52-53649d2ea6f0` | `a6cck7524tg1bwxez63ffmer` |
| Aggressive BE rejected | `2dbf25dc-a2ed-4ad2-aad7-adc421dd8144` | `dk2r2cjbp2z5hvbhrv7qu6ar` |

## Required next evidence

1. Run the exact frozen 4.0R Midas EA and a matched baseline in native MT5 Strategy Tester using the same Gold M15 Q4 2025 real-tick dataset, balance, risk, broker symbol specification and execution settings.
2. Export and preserve the exact `.set`, HTML tester report, deals CSV, open-position CSV, metadata JSON and matching decision-outcome CSV for both runs.
3. Verify dataset SHA-256, run identity, broker UTC offset, expected-versus-recorded history deal counts, and complete profit / commission / swap / fee / slippage coverage.
4. Group partial fills and closes by stable MT5 position identifier. Report unique-position win rate, planned_R, realized_net_R, expectancy, profit factor, drawdown, trade frequency and BUY/SELL results separately.
5. Compare frequency on the same eligible signal universe. Reject any candidate that reaches 87% by suppressing entries or by converting losses into tiny wins while destroying expectancy.
6. Freeze parameters before chronological out-of-sample evaluation; then complete demo execution and broker-statement reconciliation.

**Disposition: research-only. The 87% unique-position win-rate objective at non-decreasing trade frequency is not demonstrated. The 4.0R fixed-target candidate did not outperform the 3.8R baseline on this window. No live deployment or main-branch promotion.**


## 4.2R planned-target follow-up — 2026-12-26

A matched StrategyTune proxy test changed only the configured fixed final target from 4.0R to 4.2R, keeping the same entry logic, 162-position sample, BUY/SELL enablement, and 0.20R break-even trigger / +0.15R lock:

| Planned final target | Positions | Wins / losses | Win rate | Simulated P&L | Max drawdown |
|---|---:|---:|---:|---:|---:|
| 4.0R | 162 | 134 / 28 | 82.72% | +$113.97 | $53.59 |
| 4.2R | 162 | 134 / 28 | 82.72% | +$117.47 | $53.59 |

The 4.2R setting adds $3.50 simulated P&L in this sample without changing position count or win/loss distribution. This is a small proxy improvement, not evidence of statistical significance, native MT5 parity, cost-complete net expectancy, or the 87% win-rate objective. The underlying StrategyTune model does not fully account for commission, swap, and slippage. Do not promote based on this result alone.

The native implementation candidate raises `InpMinRiskReward` to 4.2R and the manual panel default to 4.5R, retaining the 0.3R manual buffer. BUY and SELL policy assertions are updated symmetrically. The 4.0R ATR extension/chase cap is unrelated and remains unchanged.
