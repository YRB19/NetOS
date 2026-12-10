# Governed intraday cutoff and closeout (ADR-63)

**Later increment:** [ADR-65 governed ORB-15 execution](governed-orb15-execution.md)
adds an explicit full-policy mode with entry caps and stop/target exits. The dated contract
below describes its original scope; the default signal-only mode is retained.

**10 December 2026, ADR-64:** [Captured ORB-15 signal binding](governed-orb15-signal.md)
now closes the governed feature/candidate boundary. Actual-entry scenario caps and range-low
stop/target execution in that broker remain open; the offline execution contract is not
inherited. Earlier descriptions below retain their scope.

The existing signed `PaperDispatcher` now accepts an explicit opt-in intraday schedule.
This advances Phase 3's internal-paper composition; it is synthetic component qualification,
not an actual operator session. The research replay implementation remains separate.

Supply `simulation.paper_intraday.intraday_policy` with four timezone-aware instants:
`opens_at`, `entry_cutoff`, `liquidate_at` and `flat_by`. They must strictly increase within
one India-local date. No clock, calendar, instrument, threshold or trading-hour default is
selected. The serialized policy pins canonical UTC times and its implementation source.
Pass the same policy to `dispatcher_policy(..., intraday_policy=...)` before deriving and
signing component hashes, and to the dispatcher at construction. Omission, altered source,
changed runtime policy, delivery costs or missing captured-feature policy refuses. Existing
operating preflight reconstructs this policy too. Historical grants/journals are not upgraded;
changed source requires newly bound operator artifacts.

The schedule requires INTRADAY costs and internally built captured features. A direct fresh
session cannot adopt it with an arbitrary logical clock: the existing sampled dispatcher
and its per-order checks are required. This remains a trusted-process composition boundary,
not protection against hostile Python code or an attestation of the host clocks.

## Entry cutoff

Before the declared opening, or at/after entry cutoff, a bound strategy's BUY becomes an
attributable HOLD with a distinct deterministic identity and rationale. SELLs still pass
through normal permissions, risk and sizing. The original strategy result is otherwise
unchanged. The original signed maximum quantity, reservations, fees and financial policies
remain authoritative.

The owner cancels confirmed pending BUY remainders at cutoff independently of feed traffic.
Booked shares, cash and fees remain. SELL remainders are retained. Normal quote execution
also cancels entries before execution if the cutoff has just been reached. Per-request
physical-time checks run before/after durable PLACE intent and immediately before ledger
booking. A cost calculation or slow persistence crossing the cutoff cannot book a later BUY.
A failure inside an intent preserves incomplete evidence; it never implies zero possible
outcome or confirmed cleanup.

## Liquidation and daily flat deadline

At/after `liquidate_at`, the owner derives zero-allocation SELL candidates from reconciled
held shares not already covered by pending SELL orders. These candidates are identified as
signed-policy liquidation, retain the bound strategy identity and captured input snapshot,
and confer no executable quantity. The original risk engine, signed cap and sizer construct
orders; current STOP, expiry, stale data, risk/rate vetoes and budget exhaustion still deny.
A strategy call cannot stall this liquidation branch. Risk vetoes remain in the decision trace.
Idle retries do not append more attempts without changed captured feed or broker state.
Automatic liquidation decisions count against the existing signed operating action budget.

The existing driver must continue to process qualified observations and call `execute_quote`
for captured books. An exit order does not consume the earlier book that motivated it. Only
a strictly later eligible quote can fill, through the original latency, liquidity, slippage,
fee, idempotency and settlement rules. Missing books, insufficient bids and partial fills
leave actual residual positions. Adverse gaps are booked at actual modeled book prices.
No stop-loss bracket, ORB strategy promotion or provider qualification is added here.

The independent watchdog fences every new-risk/feed action at `flat_by`, even with no market
traffic. It checks again through the actual physical-time effect gates. The original owner
cancels remaining orders, then records one `INTRADAY_CLOSE` observation derived from the
reconciled portfolio/lifecycle. Status exposes `intraday_outcome` with exact residual shares,
pending orders, observation time and `flat_confirmed`. A canceled order does not flatten
shares. A missing observation or `None` outcome establishes no flat completion. If broker,
risk or account evidence is incomplete, no positive outcome is manufactured.

An early `close()` only joins the owner and cancels pending orders where possible; it does
not sell holdings or qualify flatness. STOP still blocks submission/fills, including exits;
this policy cannot authorize liquidation after operator permission is withdrawn. Such a
session can fail the flat requirement and must retain its positions and evidence.

## Read-only reconstruction and remaining gates

Risk reconstruction rebuilds policy-derived candidates and original risk/sizing, verifies
entry cancellations affect BUY orders only, and checks request-bound physical receipts for
every new order/fill. It recomputes the deadline observation from accounting, rejects missing
or false flat claims even after local rechaining, and returns an immutable outcome with
`execution_reopen_allowed=False`. Independently retained minima remain required. A new empty
registry, locally rechained history or this report grants no execution permission.

See [dated qualification](qualification/2026-12-10-governed-intraday/README.md) and
[remediation progress](remediation-progress.md) for exact tests and limitations. The next
local composition step is the ORB-15 captured-feature/candidate boundary in the governed
path; the offline research adapter alone is not that binding. Before actual paper activation,
qualify permitted source/book clocks, regular-market session transitions and completed bars;
pin the instrument/tick metadata and approved risk/sizing/fee/operating inputs; provision
operator-owned roots, keys and independent receipts; then rehearse first-start, partial fill,
STOP, daily flatness and fresh-process read-only recovery on the intended host. Existing
planning proposals are not approved settings. Economic/holdout evidence remains a separate
strategy-evidence gate.

Stop on unknown authority/source/session/time, invalid required data, a risk/budget/storage
refusal, incomplete accounting or a missed flat deadline. Preserve journals and actual
positions. Never invent a closing fill, reset a used root or promote the strategy to clear
one of these gates.
