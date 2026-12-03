# Paper pending-risk reconstruction (ADR-44)

`simulation.paper_reservations` derives reservations from the original lifecycle
requests and independently replayed broker evidence. It extends ADR-43 joint settlement
inspection. It does not reopen a session or change approval, risk, sizing or fee policy.

## API and evidence

Both `PaperSettlementCoordinator` and `RecoveredSettlementView` expose:

```python
pending = view.pending_reservations(
    reference_marks,
    evaluated_at=current_utc,
    max_price_age=explicit_age_bound,
)
```

`reference_marks` maps instrument IDs to frozen `ReferenceMark(Decimal price,
available_time, evidence_id)` objects. Every held or actively reserved instrument needs
a positive finite Decimal price, a nonempty evidence ID and an aware UTC availability
time. Require `0 <= evaluated_at - available_time <= max_price_age`, with a positive
explicit age bound. Never fall back to a fill, request limit, cost basis or zero price.
Unused marks do not affect the calculation. These are caller-supplied current valuation
inputs: their timestamps/IDs do not prove provider validity or feed readiness.

The frozen result carries both journal heads, evaluation time/age bound, retained order
and approval bindings, terminal state, filled/reserved quantities, per-instrument held
and pending quantities, used marks, exact cash, BUY notional, gross exposure and active
halt IDs. `pending_intents` supplies the existing `RiskContext.pending_intents` contract.
`sizing_reservations(instrument_id)` returns copied fields for `SizingInputs`, including
the **whole-book** pending BUY notional even for a different/new candidate instrument.
Neither accessor creates a complete risk context, approval or order request.

## Reconciliation rules

- Validate unique order/approval bindings and exact original requests. Require a complete
  broker status set with matching order IDs, states, total/filled/remainder quantities
  and confirmed submission outcomes. Reject unresolved/quarantined evidence.
- For ACKNOWLEDGED/PARTIALLY_FILLED orders, reserve `original quantity - applied fills`.
  Never use the original approved ceiling as the current order quantity.
- Release a remainder only on confirmed FILLED/CANCELLED/REJECTED evidence. A cancellation
  request alone releases nothing. A local rejection without a broker order must have a
  confirmed rejected/absent submission outcome, zero fills and no broker ID.
- BUY remainders consume cash and gross/position exposure at supplied current marks.
  SELL remainders encumber settled holdings; pending BUYs are not sellable. Do not net
  opposite sides or credit unfilled sale proceeds. Gross is `sum((held + pending BUY) * mark)`.
- Reject pending SELL quantities exceeding settled holdings and BUY notional exceeding
  reconciled cash. A repriced book can fail this check while accounting inspection remains
  available. Invalid marks may be replaced for another query without poisoning accounting.
- Cash after reservations is before future transaction costs, matching the existing
  whole-book sizer convention. It is not an executable price/fee guarantee or affordability
  approval. No new numeric limit, fee assumption or dependent execution policy is selected.

The live query checks ownership, journal/checkpoint currency and existing settlement
bindings. Outside broker mutations require offline reconstruction before a new query.
The recovered query uses the frozen joint inspection result; it is a point-in-time view,
not ongoing monitoring of the source files. Reservation queries write no checkpoint,
consume no approval, grant no lease and clear no halt. Results always retain
`execution_reopen_allowed=False`. Query success does not certify current authority.

## Durability and scope

Pending quantities are derived from existing durable intent/effect and settlement
histories under ADR-43's exclusive recovery guard and external head receipts. There is
no independently mutable reservation ledger to diverge or become stale. Fresh inspection
still validates/reconstructs broker, lifecycle and portfolio before exposing this query.
The same storage limits and missing/corrupt/rollback refusal rules apply.

Unit/contract and synthetic integration checks cover partial buys, independent sells,
multiple instruments, confirmed cancellation/STOP, cancellation requests, stale/future/
missing/nonfinite marks, price-driven cash shortfalls, evidence mismatches, immutable
queries and use by the actual risk engine/sizer. Six existing actual SIGKILL boundaries
now verify pending quantities/notional and retained halts in two fresh inspector processes
per boundary. These checks qualify this component on the working tree only.

Feed-quality/transport/consumed-event recovery remains the next bounded slice. Do not
reopen until that evidence, actual risk/sizing/feed configuration and current signed
authority are reconciled through an explicit startup gate. Trusted roots/receipts/clock,
coherent rollback, operational storage and complete runner qualification remain open.
