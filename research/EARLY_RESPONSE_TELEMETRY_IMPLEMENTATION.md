# Early-Response Telemetry — Implementation Contract

## Purpose

Capture the response of an already-open position after its second and fourth completed entry-timeframe candles. This is observational telemetry for research and attribution. It is not an entry filter, trade-management policy, signal score, or automatic exit.

## Frozen response classifier

Use the setup's recorded ATR reference (exported as `SignalATR`) as the normalization basis. It is intentionally named SignalATR rather than EntryATR: the current EA stores ATR with the signal setup, and delayed fills can occur after that reference was sampled. Consumers must retain `BarsToFill` and stratify or exclude delayed fills when comparing with studies normalized by entry-time ATR.

At each checkpoint, record:
- signed close movement from actual fill price / SignalATR
- maximum favorable excursion from fill / SignalATR
- maximum adverse excursion from fill / SignalATR

Classification:
- FAILED if signed movement <= -0.15 ATR, or MAE >= MFE + 0.15 ATR
- STRONG if signed movement >= +0.15 ATR and MFE >= 0.8 × MAE
- NEUTRAL otherwise
- UNAVAILABLE if inputs or excursion provenance are invalid

## Position identity and completeness

The CSV stream `MedisTouch_EarlyResponse_v1_<symbol>.csv` includes the broker `POSITION_IDENTIFIER`, decision ID, symbol, timeframe, direction, strategy family, regime, session, volatility regime, outcome, signal ATR, fill time, bars-to-fill and bars-since-fill.

A row is complete only when:
- both bar-two and bar-four checkpoints were captured;
- the broker position identifier is nonzero;
- excursion history is complete and single-fill attribution is valid;
- the ATR reference and price observations are finite and positive where required.

Recovered snapshots, multi-fill parent decisions, missing/ambiguous excursion history and invalid ATR must remain unavailable. Never backfill or infer missing MFE/MAE from final P&L.

## Accounting and compatibility

The new telemetry uses a separate versioned CSV file. The existing Outcomes v2 file and positional schema remain unchanged. Each position is logged once when the parent outcome resolves; partial-close rows remain reconciled through the existing broker-deal ledger.

## Safety boundary

No trade entry, BUY/SELL permission, position sizing, margin admission, stop, target, trailing stop, partial close, recovery action, or execution setting is changed. The telemetry classifier has no order API and cannot change trading behavior.

## Validation requirements

- Build the self-contained EA from the modular source; do not hand-edit the generated artifact.
- Require zero-warning MetaEditor compilation and all deterministic native MT5 policy tests.
- Validate CSV header/row parity and stable position-ID uniqueness.
- On tester runs, compare checkpoint observations against native bar history and independently reconstructed deal positions.
- Do not promote an early-response management action from this telemetry alone. Any exit-policy candidate still requires paired counterfactual replay, full cost accounting, multiple walk-forward folds, locked OOS and broker-specific demo validation.
