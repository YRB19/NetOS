# Deterministic Sizing (Slice 6)

`risk_execution/sizing/sizer.py` — Stage 3 §8, TR-3. **The only module that computes an executable
share quantity and constructs an `OrderRequest`** (an AST test enforces this).

`size_order(candidate, risk_decision, SizingInputs, SizingConfig) -> SizingDecision` (never raises).

## Approval is verified, not assumed

Refused (`REFUSED_NOT_APPROVED`, no order) unless the decision is a `RiskDecision` with verdict APPROVE,
belongs to this candidate, has no failed check and a ceiling >= 1.

## Calculation (Decimal, integer shares, FLOOR)

* BUY: `target_value = size_hint x equity x (1 - cash_buffer)`;
  `qty = floor((target_value - (held + pending_buy) x price) / price)`,
  then `min(qty, risk ceiling, affordable)` where
  `affordable = floor((cash - pending_buy_notional)/price)`.
  Pending sells release neither holdings for a replacement BUY nor spendable proceeds.
* SELL: `size_hint == 0` -> full exit of the unencumbered holding; else keep `floor(size_hint x equity x (1-buffer) / price)`.
  Clamped to `[0, ceiling, holding]`.
* `min_trade_notional` skips small partial trades (full exits exempt). Zero qty => `NO_TRADE` with reason.
* **Residual cash** is reported *before* transaction costs. Costs are not in the affordability clamp;
  `cash_buffer` is the explicit allowance and the broker rejects an unaffordable fill (never silent).
* Invalid input (price <= 0/NaN/inf/None, equity <= 0, missing portfolio, `size_hint` NaN/inf/<0/>1/None,
  bad pending counts, invalid config) => `REJECTED_INVALID_INPUT`. Zero `size_hint` BUY => `NO_TRADE`.
* Never negative, never fractional, never above the ceiling; identical inputs give identical outputs.

`OrderRequest`: MARKET, `risk_decision_id` link, deterministic `idempotency_key`. The existing contract has no
strategy/config fields; those travel in `SizingDecision`, `DecisionRecord` and the pipeline artifacts.

## Config

`SizingConfig(label, cash_buffer in [0,1), min_trade_notional)`; payload is part of experiment identity.
Its `reservation_policy=pending-buys-only-whole-book-v1` versions the corrected behavior.

`SizingInputs.pending_buy_qty` and `pending_sell_qty` describe the candidate instrument's
unfilled remainders. `pending_buy_notional` is a finite nonnegative Decimal covering **all**
unfilled buys across the account at current reference prices, including that instrument.
It cannot be smaller than the candidate's own pending buy value. `None` retains the
single-instrument calculation (`pending_buy_qty x price`); multi-instrument callers must
supply the aggregate. The replay runner does so before every submission, and the journal
records the amount actually used. Filled quantities are booked in cash/positions and
removed from the remainder; confirmed cancellation/rejection releases only the remainder.

## Limitations

No lot sizes, price bands, margin, tax or impact model; reference price is the cycle's last close while
fills occur at the next open, so realised notional differs (rejection if cash is short).
Reservations are reference-price notionals before fees, not guaranteed maximum fill
costs or a broker margin/settlement model. The low-level broker/lifecycle APIs do not
independently reconstruct an account-wide reservation book. No concurrent or restarted
tick-driven session is qualified by these synthetic runner tests.
