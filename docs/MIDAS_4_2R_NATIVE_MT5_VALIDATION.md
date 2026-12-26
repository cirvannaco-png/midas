# Midas 4.2R native MT5 validation protocol

**Status:** prepared; execution is blocked pending the operator's IC Markets (KE) MT5 demo-terminal evidence. This protocol does not authorize live trading.

## Question being tested

Does raising the automated minimum structural final-target admission floor from 4.0R to 4.2R improve risk-adjusted, cost-inclusive results without reducing qualified trade frequency or disabling either direction?

This is a test of the actual Midas EA, not the StrategyTune fixed-exit proxy. The EA's target selector remains structural (internal liquidity, external liquidity, weekly level, ATR fallback). `InpMinRiskReward` rejects an automated setup if its structural final target is below the configured floor; it does not rewrite the target price to exactly 4.2R.

## Frozen variants

Use these exact repository revisions and compile each flattened single-file EA from its own revision:

- Baseline: branch `research/4-0r-minimum-final-target-20261221`, base commit `da82008e2377247063219554cf0b3173dd73eb88`, automated `InpMinRiskReward=4.0`.
- Candidate: branch `research/4-2r-minimum-final-target-20261226`, commit `e1303c49cd614b4e783308d3dc880c5cbf0c9d6c`, automated `InpMinRiskReward=4.2`.

The intended automated-policy difference is the 0.2R admission floor. Candidate manual-panel default is 4.5R (0.3R buffer); the baseline manual default is 4.3R. Manual chart trading must remain unused in both Strategy Tester runs. Record every input from the actual `.set` files and verify no other strategy, risk, execution, or management input differs.

The EA source commit and flattened EA hash must be recorded for each variant. Do not copy the candidate binary into the baseline run or vice versa.

## Step 1 — capture the broker contract

Follow [IC Markets (KE) MT5 benchmark capture](IC_MARKETS_KE_MT5_BENCHMARK_CAPTURE.md):

1. Use the exact IC Markets (KE) Raw Spread MT5 **demo** server and exact Gold symbol label (including suffix).
2. Compile and run `development/EA/tests/BrokerSpecSnapshot.mq5` in the connected terminal.
3. Retrieve `MidasBrokerSpec_*.csv` from MT5 Common Files.
4. Review the file for personal or account-identifying information before sharing. The script is designed not to export account number, account holder name, or credentials.
5. Capture the actual account commission schedule and currency basis. Published tariffs are reference only; actual demo deal history and broker schedule are authoritative.

Do not guess symbol digits, tick size/value, contract size, lot constraints, execution/filling mode, swaps, margin, account currency or leverage.

## Step 2 — establish historical server time

Obtain broker-confirmed historical MT5 server UTC offsets for the entire proposed test period, including every daylight-saving transition. Store the source and offset minutes for each segment. Split the tester runs at every offset change and set `InpTesterServerUtcOffsetMinutes` from that evidence.

The current server clock minus PC GMT in the broker snapshot is diagnostic only. It is not historical timezone evidence. Leave the exporter offset at its fail-closed sentinel until the correct segment offset is confirmed.

## Step 3 — freeze the real-tick dataset and test windows

- Symbol: exact captured IC Markets Gold symbol.
- Timeframe: M15.
- Model: **Every tick based on real ticks** (MT5 model 4).
- Same broker-server history, immutable tick archive and SHA-256 for both variants.
- Same warm-up, test period, locked OOS period, and post-OOS maturation tail.
- Use chronological windows declared before inspecting candidate results. Keep the final holdout untouched; do not tune the floor from its outcomes.
- If the broker cannot provide real ticks for the chosen interval, mark the run blocked. Do not substitute generated ticks or StrategyTune candles.

For a first controlled comparison, use the same fully completed historical interval for both builds, with an explicit locked OOS tail. Do not mix different date ranges or refreshed history between runs.

## Step 4 — exact matched settings

Keep identical between variants:

- terminal build, broker server, exact symbol, timeframe, tick archive and modelling mode;
- initial balance, account currency, leverage, margin/account mode and fill policy;
- spread treatment, commission, swaps, fees and declared slippage assumptions;
- every strategy, session, news, confidence, structure, stop, trailing, partial-close and recovery input;
- risk percentage, Gold KES cash-risk cap, FX conversion symbol/rate provenance, max concurrent positions and portfolio limits;
- execution delay and all tester settings.

For isolated Strategy Tester research only, MT5 does not permit WebRequest. Leave bridge URL/key blank and set `InpRequireExecutionLedger=false` in the tester preset only. This does not validate the bridge. Never carry this override into demo-forward or live-candidate operation.

The only automated strategy-policy input allowed to differ is `InpMinRiskReward`: 4.0 baseline versus 4.2 candidate. Manual panel default differences are irrelevant only if no manual trades are generated; confirm that condition in the logs.

## Step 5 — run and export both variants

Run the baseline and candidate separately in the same terminal against the same immutable history. For each run preserve:

1. Actual `.set` file.
2. Exact Strategy Tester `.ini` or equivalent full tester configuration export.
3. Native Strategy Tester HTML report.
4. Full deal-history CSV, including position identifier, deal entry/type, time, volume, profit, commission, swap, fee, and risk/decision attribution fields where available.
5. Open/incomplete position-ID CSV (header-only if none remain).
6. Tester Journal and Experts logs.
7. EA source commit, flattened EA SHA-256, terminal build, broker snapshot and dataset archive SHA-256.
8. Screenshot/export proving model 4 real ticks, symbol, period, deposit, leverage, execution delay and commission configuration.

Do not call raw deal rows "trades". Reconstruct unique positions by broker position identifier and aggregate all partial exits, commission, swap and fees exactly once. Keep open/censored positions separate from completed wins/losses. Preserve BUY and SELL independently.

## Required metrics and acceptance

Report baseline and candidate side by side:

- qualified signals, accepted entries and completed unique positions;
- frequency by week/month and BUY/SELL, including rejected-signal reason counts;
- structural planned R at entry, separately from realised net R;
- 1R, 2R, 3R, 4R and 4.2R MFE reach rates (excursion is not a realised TP hit);
- unique-position win rate and loss rate;
- net expectancy in cash and R after profit, commission, swap and fees;
- average net winner R, average absolute loser R, payoff ratio and profit factor;
- closed-position drawdown plus native tester equity drawdown;
- consecutive losses, exposure, rejected minimum-lot cases and incomplete attribution coverage;
- separate BUY and SELL outcomes.

Promotion criteria remain conjunctive: target 87% unique-position win rate, non-decreasing qualified trade frequency, both BUY and SELL enabled, and positive cost-inclusive net expectancy on locked OOS. Also require adequate sample size, independent review, and broker-demo reconciliation. Do not lower entry filters, remove BUY, or alter risk to force the headline win rate.

## Current status and handoff

Engineering CI for the candidate commit passed, including MetaEditor compilation and deterministic policy tests. That does not establish profitability.

The native MT5 test cannot be executed from the GitHub connector: it requires the operator's installed Windows MT5 terminal, authenticated demo server, downloaded broker real ticks and broker-side account settings. No broker credentials should be sent in chat or committed.

**Next evidence needed:** upload the reviewed `MidasBrokerSpec_*.csv`, broker-confirmed historical server-offset evidence, and then the two native tester evidence bundles. Once supplied, run the repository's MT5 artifact comparators and fail closed on any context mismatch or unknown transaction cost.

Until all gates pass, PR #64 stays draft, unmerged and research-only.