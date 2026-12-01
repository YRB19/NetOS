# Simulated Broker (Slice 6, ADR-8)

`risk_execution/broker/interface.py` (broker-neutral `BrokerAdapter` protocol, §10) and
`risk_execution/broker/adapters/simulated.py` (`SimulatedBrokerAdapter`). Offline, deterministic, no
credentials, no network, no SDK, no wall clock (time is injected with `set_simulated_time`).
**This is not live execution and not realistic market microstructure.**

## Interface

`authenticate` (refuses any credentials: `CredentialsNotSupported`), `get_account_state`, `get_positions`,
`place_order`, `modify_order` (unsupported), `cancel_order`, `get_order_status`, `get_fills`, plus
simulation-only `advance(timestamp, open_prices)`, `ledger_snapshot()` and the test-only fault hook
`inject_ambiguous_response`.

## Lifecycle — the Order state machine as amended by ADR-11

`CANDIDATE -> APPROVED -> SUBMITTED -> ACKNOWLEDGED -> PARTIALLY_FILLED / FILLED`, `ACKNOWLEDGED -> CANCELLED` and
`PARTIALLY_FILLED -> CANCELLED` (both only on a **broker-confirmed** cancel), `REJECTED`, `RECONCILIATION_REQUIRED`.
`cancel_order` on this simulator cancels an ACKNOWLEDGED or PARTIALLY_FILLED order and returns the CANCELLED status (fills already
executed are preserved); cancelling an already-terminal order still raises `InvalidOrderTransition`. The edge was added by
ADR-11 (Slice 7 closure; **pending operator ratification** — see docs/order-state-machine-reconciliation.md §9). This replaces the
earlier text that said cancelling an unfilled ACKNOWLEDGED order was forbidden.

## Explicit fill assumption (`FULL_OR_FIXED_FRACTION_AT_NEXT_BAR_OPEN_NO_SLIPPAGE`)

MARKET only (LIMIT and fractional quantity => REJECTED). Fill price = bar **open** of the first bar strictly after
acceptance. No slippage, impact or queueing. Default: full fill. Optional deterministic partial fills:
`max(1, floor(quantity x max_fill_fraction_per_bar))` per bar of the *original* quantity; remainder may be
cancelled. SELLs execute before BUYs within a bar. V3 charges incremental cumulative-order
fees from the shared India-equity schedule (ADR-39). Each cumulative component is rounded
to paisa HALF_UP, then its previously booked value is subtracted. The policy
`india-order-cumulative-components-v1` covers all six components and is recorded in config
identity and charge notes. Thus delivery-flat brokerage applies once per order, and
fragmentation cannot change cumulative component totals for equal executed turnover.
Only successful fills advance the order accumulator. A fill the broker cannot afford
(cash/position) => REJECTED (or remainder CANCELLED), never silent. Production broker/daily/
delivery-debit fee qualification and durable broker fee-state recovery remain open.

## Determinism and idempotency

Order/broker/fill ids derive from the request's idempotency key. Since `simulated-broker-v2`
(ADR-38), the key binds the original frozen `OrderRequest`, including instrument, side,
quantity, order type, price terms and risk-decision identity. An equal retry returns the
existing order (`duplicate=True`), including its current fills/terminal state. Changed terms
raise `IdempotencyConflict` (a `BrokerRequestError`) without changing the original order,
ledger or sequence. Conflicts increment `conflicting_submissions`, never the duplicate count.
Numeric equality such as quantity `10` versus `10.0` is preserved; no rounding or hash-only
comparison is used. All current request fields participate in equality.

Known-key checks precede new-request clock/fault handling. Equal retries and conflicts do
not consume the test-only next-placement fault. A lost acceptance response still binds the
original request. Even a rejected, cancelled or filled order keeps its binding. Scope is
one broker instance/account ledger, shared across its authentication calls; there is no
multi-account request field, durable broker restore or cross-instance registry.

The lifecycle independently rejects changed local retries before any adapter call, logs
and checkpoints an `IDEMPOTENCY_CONFLICT` halt when a store is configured, and preserves
the trusted original order and its later legitimate fills. An exact retry also requires a
matching valid approval argument. A conflicting order already at the broker is a separate
unresolved submission condition: never accept it or its later events by key alone.
See `order-state-machine-reconciliation.md` for that recovery boundary.

## Reconciliation

The broker keeps its **own** cash/position ledger. After every settlement the pipeline compares it with the
research portfolio (`simulation/reconcile.py`); disagreement fails the run (`RECONCILIATION_REQUIRED`). Each
`BrokerFillReport` carries order id, fill id, quantity, price, timestamp, state, risk-decision id,
idempotency key, charges and adapter id/version. An order in RECONCILIATION_REQUIRED is never filled and fails
the run closed. The broker never touches strategy state.

## Where the pipeline lives

`simulation/` (new leaf package, ADR-9 in `dependency-decisions.md`) wires strategy -> risk -> sizing -> broker ->
portfolio so the Slice 5 rule `research -X-> risk_execution` stays intact.
