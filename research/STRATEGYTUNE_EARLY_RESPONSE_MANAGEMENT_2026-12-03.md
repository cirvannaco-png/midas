# Midas Early-Response Management Study — 2026-12-03

## Decision

**Do not enable a universal early-response exit or partial-close rule in the production EA.** The concept has measurable drawdown-reduction potential, but it does not generalize as a profitability improvement across the tested markets and chronological periods. Record the early-response state as a research/diagnostic dimension; keep all live execution behavior unchanged until native MT5, position-level and cost-inclusive evidence clears the existing release gates.

This report is a research integration, not a production strategy promotion. The 87% completed-position win-rate objective remains unchanged and has not been achieved by these tests.

## Hypothesis

The prior event studies found that a trade's first two to four completed bars contain useful information about its subsequent path:

- **Strong response:** signed movement is at least +0.15 entry ATR and favorable excursion is at least 0.8 × adverse excursion.
- **Failed response:** signed movement is at most −0.15 entry ATR, or adverse excursion exceeds favorable excursion by at least 0.15 entry ATR.
- **Neutral response:** neither condition is met.

The proposed shared layer evaluates response after entry rather than filtering entry signals. The tests below evaluate two actions:

1. **Early exit:** close the full position when the failed-response condition is true after two completed bars.
2. **Adaptive partial:** close 50% at bar two on failure; at bar four close the remainder if failure persists, otherwise retain the remainder under its original SL/TP.

Strong and neutral responses retain the original management. The baseline leaves all positions under the original fixed SL/TP.

## Matched research configuration

| Parameter | EURUSD liquidity-sweep engine | Gold breakout/continuation engine |
|---|---|---|
| Data provider | IC Markets | IC Markets |
| Timeframe | M15 | M15 |
| Starting balance | USD 1,500 | USD 1,500 |
| Entry logic | Midas LSR v0.4 Soft Confirm, default rules reconstructed in the research harness | Midas Adaptive Core v0.5 Breakout Retest, default rules reconstructed in the research harness |
| Risk per entry | 0.35% | 0.40% |
| Initial stop / target | Existing sweep-derived stop; 1.5R target | 1.6 ATR stop; 1.6R target |
| Entry constraints | 06:00–17:00 UTC, max 2 entries/day, 180-minute cooldown, existing regime and spread gates | Max 2 entries/day, 180-minute cooldown, existing spread and signal logic |
| Development period | 2025-01-01 to 2025-12-31 | 2025-01-01 to 2025-12-31 |
| Later period | 2026-01-01 to 2026-11-30 | 2026-01-01 to 2026-11-30 |

All runs used the same entry logic and risk settings within each instrument-period comparison. The early-exit overlay does not block an entry signal; earlier position closure can allow the engine to take a subsequent opportunity sooner, so total entries need not be identical.

StrategyTune fills use recorded bid/ask quotes, so ordinary spread is represented. The platform has no commission, swap or additional slippage model. These are therefore gross research results, not broker-cost-complete results. The harness is a research reimplementation of the saved StrategyTune strategy defaults, not native MQL5 parity or an MT5 Strategy Tester result.

## EURUSD — liquidity-sweep reversal

### Full exit on failed response at bar two

| Period | Management | Closed records | Wins / losses | Win rate | Net P&L | PF proxy | Max drawdown |
|---|---|---:|---:|---:|---:|---:|---:|
| 2025 | Baseline | 150 | 48 / 102 | 32.0% | −$140.53 | 0.686 | $213.27 |
| 2025 | Early exit | 150 | 41 / 109 | 27.3% | −$70.04 | 0.762 | $139.18 |
| 2026 Jan–Nov | Baseline | 107 | 44 / 63 | 41.1% | +$20.65 | 1.067 | $52.23 |
| 2026 Jan–Nov | Early exit | 109 | 40 / 69 | 36.7% | +$51.12 | 1.226 | $40.60 |

Early exit reduced the 2025 loss by about half and reduced drawdown, but did not make the strategy profitable. In 2026 it improved gross P&L and drawdown, while lowering win rate. The effect is therefore regime-sensitive: it reduces exposure to some failures but also exits trades that would otherwise have remained open.

### Adaptive partial reduction

| Period | Closed records* | Net P&L | Max drawdown | Failed at bar 2 | Failed again at bar 4 | Recovered by bar 4 |
|---|---:|---:|---:|---:|---:|---:|
| 2025 | 222 | −$79.84 | $151.55 | 72 | 40 | 11 |
| 2026 Jan–Nov | 146 | +$32.64 | $47.39 | 37 | 23 | 6 |

*Partial closes create multiple close records for one opening position. These counts are not unique completed positions; record-level win rate and PF must not be compared with whole-position statistics without grouping by openingFillId. Adaptive reduction remained inferior to full early exit on net P&L and drawdown in both periods.

## Gold — breakout/continuation engine

### Full exit on failed response at bar two

| Period | Management | Closed records | Wins / losses | Win rate | Net P&L | PF proxy | Max drawdown |
|---|---|---:|---:|---:|---:|---:|---:|
| 2025 | Baseline | 387 | 165 / 222 | 42.6% | +$256.35 | 1.190 | $79.54 |
| 2025 | Early exit | 388 | 135 / 252 | 34.8% | +$111.03 | 1.111 | $70.98 |
| 2026 Jan–Nov | Baseline | 358 | 128 / 230 | 35.8% | −$137.20 | 0.880 | $169.61 |
| 2026 Jan–Nov | Early exit | 364 | 119 / 245 | 32.7% | −$53.64 | 0.941 | $107.69 |

The overlay materially reduced drawdown and the 2026 loss, but it gave up more than half of the baseline's 2025 profit. It did not turn the 2026 Gold engine profitable. As with EURUSD, the lower drawdown comes with a lower win rate and earlier exit from some eventual winners.

### Adaptive partial reduction

| Period | Closed records* | Net P&L | Max drawdown | Failed at bar 2 | Failed again at bar 4 | Recovered by bar 4 |
|---|---:|---:|---:|---:|---:|---:|
| 2025 | 532 | +$128.13 | $82.99 | 144 | 70 | 23 |
| 2026 Jan–Nov | 493 | −$89.37 | $119.20 | 131 | 65 | 22 |

*Partial-close records are not unique positions. Whole-position attribution must group all rows by openingFillId before computing win rate, PF or expectancy. Adaptive reduction retained more 2025 profit than the full early exit, but still surrendered about half of baseline P&L and remained negative in 2026.

## Interpretation

1. **Early response is a real diagnostic variable, not yet a universal exit rule.** It reduced drawdown in both tested engines and both periods.
2. **The full exit has the clearest, simplest effect.** It reduces losses but can also truncate profitable positions. Its P&L effect changed materially across chronological periods.
3. **The adaptive partial-close rule is not validated.** It increases close-record counts and requires position-level reconstruction before any win-rate or PF claim. Its net result did not beat the simpler early exit in these tests.
4. **Do not add a universal hard exit.** The 2025 Gold result is the clearest warning: risk fell, but profit was sharply reduced. Risk reduction alone is not sufficient evidence of positive expectancy.
5. **Do not tune the threshold to these samples.** The +0.15 ATR / 0.8 MFE-to-MAE rule remains frozen for any independent replication. No threshold sweep is justified by these results.

## Integration into canonical Midas

This research is recorded as a rejected-for-production management candidate. No production MQL5 source, entry admission, BUY/SELL logic, risk sizing, margin reservation, initial stops, take profits, trailing stops, partial-close defaults, ledger/recovery behavior or broker execution settings are changed.

The next safe integration step is **telemetry-first**:

- Capture the entry ATR and openingFillId for each position.
- Record signed return, MFE, MAE and response state at completed bars two and four.
- Preserve direction, strategy family, regime, session, symbol, broker and quote-cost provenance.
- Reconcile every partial-close row to the whole opening position before calculating completed-position win rate, PF or expectancy.
- Keep response state observational; it must not alter orders or risk by default.
- Use the existing native MT5 tester attribution pipeline and locked chronological OOS ledger for any further test.

## Promotion gates

No production promotion unless all are met:

- At least 100 completed positions per evaluated cohort, reconstructed by openingFillId.
- Completed-position win rate at or above the existing 70% absolute research floor; the 87% target remains the objective.
- PF at least 1.05 and positive net expectancy after signed commission, swap, fees and incremental execution-cost stress.
- Multiple chronological folds, including untouched OOS windows; no threshold selection on the OOS data.
- No unacceptable trade-frequency collapse or systematic loss of eventual winners.
- Full attribution coverage and native MT5 real-tick validation on the target broker(s), followed by demo execution and restart/reconciliation tests.

Until those gates pass, the response state remains research telemetry only.
