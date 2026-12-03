# Fresh governed paper composition (ADR-47)

`simulation.fresh_paper_session.FreshPaperSession` is an opt-in component composing the
bound strategy, existing risk engine/sizer, signed durable broker, settlement and captured
feed. This is synthetic/offline integration evidence, not an operational runner or provider
qualification. Phase 3 remains PARTIALLY COMPLETE. Used-session reopening stays blocked.

## Bootstrap and API

The caller supplies the actual configured components, read-only PaperSessionAuthority,
explicit clock and an already acquired PaperSessionLease over an unused initialized broker
journal. Provisioning/signing AUTHORIZE, keys, roots and external receipts remain outside
this component. Compute role hashes using `bind_paper_configuration` before signing.
Do not use an assessment result as permission. Construction binds the broker to that lease
and validates current authority/configuration before creating settlement/feed evidence.
Evidence initialization marks ownership used; a failure never resets ownership or rolls
back initialized histories. The caller retains cleanup responsibility if construction fails.

The session takes responsibility for closing the supplied lease through `close()`. No public
API accepts RiskDecision, OrderRequest, quantities, caller portfolio/marks, RiskContext,
peak, latch, rate history or an arbitrary executable tick. Entry points:

- `process(item)` and `assess(observation)` record existing typed feed evidence.
- `decide(snapshots)` invokes the bound strategy and internally evaluates risk and sizing
  against the current signed universe and current reconciled ledger/feed inputs.
- `execute_quote(instrument_id)` permits only the current captured eligible quote and
  existing consumed-liquidity path, then books fills through lifecycle/portfolio settlement.
- `reconcile()` performs the existing safety-only heartbeat, including STOP/expiry-driven
  confirmed cancellation. `cancel(key)` explicitly cancels a confirmed pending order. Neither
  submits orders or executes quotes; both remain callable after a wrapper denial.
- `snapshot()` returns copied accounting/history heads and session diagnostics. `close()`
  closes ownership; there is no reset, adoption, grant writer or reopen method.

A nonblocking per-session lock rejects concurrent/reentrant actions. Actual configured
artifacts are rederived and compared before every feed/decision/quote action. Require the
lease's current owner and the existing current signed identity/configuration permission.
Hold the shared operator-control lock across each bounded risk/sizing/submission or quote
execution, with the ledger lease already held. Arbitrary strategy generation runs outside
that shared control lock; repeat current STOP/expiry/configuration checks afterwards, for
each candidate, after sizing and even after a zero-candidate cycle. Existing broker checks
remain in force. STOP writers can wait behind a bounded protected action; cached decisions
never authorize a later fill. A replacement grant is not silently adopted by a session pinned
to its original authorization ID.

Known authority/configuration denials become PaperSessionBlocked; existing feed, journal,
settlement or storage exceptions remain visible. Any action exception conservatively latches
the wrapper failed, preventing further new-risk/feed actions. Cancellation/reconciliation
and inspection remain available when their underlying durable histories are coherent.
There is no automatic continuation after repair or transient loss. No automatic stop watcher
is introduced: an external driver must call reconcile/cancel when no market event arrives.

## Derived risk and sizing state

Construct the permitted universe from current grant instruments. Require one unique current
FeatureSnapshot per permitted instrument with the exact universe version/permission flag.
Reject stale/future cycle timestamps, missing/duplicate snapshots, duplicate strategy outputs
and wrong strategy attribution. Inputs remain trusted feature snapshots; this API does not
build features from captured raw history or independently prove point-in-time feature/source
availability, promotion provenance or a caller's snapshot contents. That broader data/feature
composition still needs qualification.

Only captured execution-eligible, current quote marks can value held and pending names or
size candidates. Require healthy bar quality and usable quote coverage. Derive PortfolioState
from reconciled cash/holdings, retaining exact Decimal cash/cost fields through the existing
domain object contract. Reconstruct whole-book pending BUY notional/shares and SELL share
encumbrance before each decision and execution. SELLs supply no unfilled proceeds/exposure
credit. Check existing gross/leverage/position limits and active halts before allowing new
risk. Apply the actual RiskEngine RR checks before sizing; a veto never reaches sizing.
Cap an approved quantity ceiling by the current signed grant, recording OPERATOR-QTY and its
control digest. Only size_order may construct the submitted request. Preserve all existing
financial numeric/fee policies, including cash reservation before future fees.

Start peak equity at actual initial capital for this fresh ledger. Observe it at decisions,
quote execution and valid feed captures while exposure exists. Latch actual RiskEngine
peak-to-trough drawdown breaches, preserve the latch across rebounds, reject subsequent BUY
approvals and prevent pending BUY fills in a breached instrument. Track submission attempts
accepted by the coordinator and prune the rolling rate history using the signed risk
configuration's existing window. Recompute pending reservations for each order. No input
allows callers to reset these values; Python private attributes remain a trusted-process
convention, not an isolation boundary. Invalid/missing marks block valuation; this is an
observed-mark peak, not proof that all intervening market extremes were captured.

Peak/latch/rate/previous-universe state is in memory in this bounded component. Broker,
settlement and feed effects remain durable. A crash cannot restart this wrapper with empty
risk memory because used-lease acquisition and component constructors refuse reuse. Fresh
read-only reconstruction remains available; restoring that additional risk state for an
execution restart requires another explicit policy and durable contract.

## Time contract and boundaries

The existing durable feed/broker API requires an explicit sampled UTC processing clock:
the same action's supplied timestamp and broker clock must agree exactly. This wrapper also
requires its decision cycle sample to stay stable through generation/risk/sizing/submission;
a changed sample refuses STALE_CYCLE and regression refuses CLOCK_REGRESSION. This deliberately
qualifies an injected logical-clock composition. Passing datetime.now directly will generally
fail the equality contract. It is not a qualified wall-clock dispatcher, event scheduler or
clock-provenance service. A driver must safely sample trusted time and refresh current
permission at actual dispatch; no lease over future wall time or permission to cache expired
control evidence is implied. Slow/stalled strategy execution and stop-delivery failures need
bounded scheduling/watchdog qualification before operation.

Local source hashes and configuration descriptors retain ADR-46's trust limits: no loaded
bytecode, transitive dependency, hostile Python object, key custody or OS-isolation attestation.
The wrapper does not make raw research adapters inaccessible to trusted in-process code.
It grants no live/customer-account execution permission and installs no real operator grant.
Returned candidate/risk/sizing rows are diagnostics; this slice does not add a full durable
feature/decision trace for risk vetoes or no-trades.

## Verification and next experiment

Forty-six synthetic tests cover actual strategy/risk/sizing/feed-to-settlement, capped signed
quantity, duplicate quote conservation, current STOP/revocation/expiry on every action,
configuration changes before and during strategy/sizing, empty-cycle STOP, clock changes,
strict snapshot/strategy contracts, healthy mark substitution, pending reservations/rate,
drawdown latch and blocked pending fills, locks at submission, cancellation after denial,
concurrency and used-session restart refusal. Actual composed histories reconcile through
fresh read-only startup reconstruction with reopening still false. Existing fresh-process
and SIGKILL tests for lower components run in the full/focused suites; this slice does not
claim a new operating-session or power-loss qualification. Commands/counts are in
`remediation-progress.md`.

Next experiment: a bounded sampled-clock dispatcher with independent STOP/expiry heartbeat
and fail-closed slow/stalled action handling, tested with an injected clock and no provider.
Keep used-session reopening blocked. Stop if a cached sample outlives current permission,
STOP delivery failure allows new risk, replay replenishes liquidity, effects duplicate or
incomplete evidence yields an execution capability. Trusted bootstrap, durable complete risk/
decision provenance, full feature composition, coherent rollback and operating qualification
remain open.

## Follow-up — ADR-48

`paper-dispatcher.md` now supplies an opt-in dedicated owner, fixed logical action samples,
actual-time control/eligibility checks, bounded caller waits and independent STOP/TTL/expiry
maintenance. It acquires its own fresh lease on the owner thread; the caller must not pass
an already acquired thread-bound lease. This supersedes the earlier open dispatcher experiment
for that component. Hard real-time/process stall guarantees and trusted clock/bootstrap
qualification remain open; used-session reopening is still forbidden.
