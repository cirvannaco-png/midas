# Native MT5 Deal Attribution and Slippage Evidence

## Purpose

The Strategy Tester deal export supports position-level strategy/regime analysis and explicit execution-cost coverage. This is research telemetry only. It does not change order admission, sizing, stops, targets, or live execution.

## Attribution lineage

- Each opening deal reads the originating order comment and parses the EA decision identity (MT#decision:Lleg).
- The active outcome tracker supplies the selected strategy and market regime for that decision.
- The exporter stores that identity against the stable MT5 DEAL_POSITION_ID.
- Partial exits and later deal rows inherit the original position attribution from that stable identifier.
- Netting reversals are different: MT5 reports DEAL_ENTRY_INOUT, and POSITION_IDENTIFIER is preserved while the exposure direction changes. One identifier can then span multiple decision lineages. The exporter marks that position's attribution CONFLICT, and the position ledger excludes any position history containing INOUT rather than blending the old and reversed exposure.
- Conflicting labels for one position are marked CONFLICT; missing lineage is UNTAGGED. Neither is silently guessed.
- The native CSV carries decision_id, strategy, and regime on every deal row. The Python ledger verifies that a completed position has consistent labels before grouping it.

## Slippage measurement

- The reference is the historical order's ORDER_PRICE_OPEN, not a bar close or a later quote.
- Slippage is calculated only when the historical order is a market ORDER_TYPE_BUY or ORDER_TYPE_SELL, the deal direction matches, and the reference price and point size are valid.
- Signed points are adverse-positive and favorable-negative: BUY uses (fill - requested) / point; SELL uses (requested - fill) / point.
- Adverse cash cost is calculated with OrderCalcProfit from requested price to actual fill and floored at zero. For closing deals, the calculation uses the opposite hypothetical position direction so an adverse close fill has the correct cost sign. Favorable execution is retained as negative points and zero adverse cash cost.
- DEAL_ENTRY_INOUT reversal deals remain unknown for slippage: one deal contains both the close of the old exposure and the opening of residual opposite exposure, so one directional cash-cost calculation would be misleading.
- Pending stop/limit orders are not scored by this field. Their trigger gaps and limit-price improvement are different execution phenomena; this export leaves them unknown rather than mislabelling them as market slippage.
- If requested price, direction, or cash conversion is unavailable, the CSV writes blank numeric slippage fields and slippage_known=false. The ledger never converts missing evidence into zero.

## Position-level metrics

- A position's slippage cost is complete only if every deal row for that position has known slippage.
- Incomplete positions retain slippage_cost_cash=null; the report separately shows known/unknown counts and coverage.
- The report includes decision, strategy, and regime attribution coverage, so missing lineage cannot masquerade as a fully attributed sample.
- Commission, swap, fees, and realized profit remain separately exported and netted by the existing position-ledger rules.

## Validation limits

This establishes the export's data contract and arithmetic, not that Strategy Tester order-price semantics replicate live broker execution. Verify requested-price semantics on representative market orders in MT5 Strategy Tester and compare against broker demo fills before using these figures to promote an exit or strategy configuration.

## Immutable planned target and R attribution

- For each opening fill, the exporter reads ORDER_SL and ORDER_TP from the historical entry order. The original planned_target_price is retained on the deal row; it is not reconstructed from the position's current TP after later stop/target management.
- Each opening fill also exports its actual fill price and its own initial stop-risk cash. Partial entry fills are treated as separate risk contributions to one position.
- The analyzer calculates each fill's planned R from BUY/SELL geometry: reward distance divided by initial stop distance. It weights fill-level planned R by that fill's initial risk cash to produce one position-level planned_R.
- Missing entry target, stop, fill price, or positive initial risk; invalid direction geometry; or conflicting entry-fill target/stop metadata makes planned R unknown or the position conflicting. Completed positions with unprovable planned R are excluded by a fail-closed error.
- realized_net_R is calculated separately as the position's realized net cashflow (profit + commission + swap + fees) divided by the sum of initial risk cash across opening fills. Exit-row risk values are ignored, so partial exits cannot double-count the denominator.
- Planned R describes the entry-time reward/risk geometry. Realized net R describes the outcome after broker cashflows. Neither value is substituted for the other.

## Tester session provenance

- The tester session classifier converts broker server time to UTC only with the explicit InpTesterServerUtcOffsetMinutes input. The offset must be verified for the historical test window; split tests at broker DST offset changes.
- An unset or invalid offset produces SESSION_UNKNOWN; when session filtering is enabled, unknown session classification fails closed rather than treating server time as UTC.
- EU and US DST transitions use their documented UTC transition instants and are covered by deterministic native policy tests.
