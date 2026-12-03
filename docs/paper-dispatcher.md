# Bounded sampled-clock dispatcher (ADR-48)

`simulation.paper_dispatcher.PaperDispatcher` adds an opt-in clock/STOP driver around
FreshPaperSession. Thirty-one injected-time and synthetic signed-control tests exercise it.
This is working-tree component evidence, not an operating session, provider qualification or
process/OS attestation. Phase 3 remains PARTIALLY COMPLETE; used-session reopening is blocked.

**ADR-49 follow-up:** the current dispatcher requires a derived timing/source policy in
the signed data artifact and records durable observed risk memory and physical gate/window
receipts. See [the current recovery contract](paper-risk-memory.md). Statements below about
unsigned bounds or absent durable risk/physical receipts describe ADR-48's historical
boundary; they are superseded by ADR-49. Clock provisioning/attestation and complete feature/
decision provenance remain open. Snapshot/status now also report risk evidence metadata.

## ADR-52 follow-up — OS elapsed time and process fault qualification

Current signed dispatch policy is `paper-dispatch-policy-v2`, binding stdlib `time.monotonic`
and changed source. Owner gates enforce OS elapsed time through initial clock I/O, permission/
market checks, receipt buffering and final evidence acknowledgment. Watchdog action/heartbeat
ages and probe budgets also use OS time, so frozen injected clocks cannot hide a suspended
process or renew stale heartbeat permission. V2 receipts add three independently verified
local OS samples. Old policy/artifacts are not silently upgraded, re-signed or reopened.

Independent synthetic parent/child tests exercise kernel-confirmed SIGSTOP/SIGCONT/SIGKILL,
actual account/ledger exclusion, committed versus blocked STOP writers, delayed intent/
effect/control/cost boundaries and read-only recovery. This is not a production supervisor
or OS/clock attestation. See `paper-process-supervision.md` and remediation progress. The
ADR-48 descriptions below of caller/watchdog-only real wait protection describe the older
contract; ADR-52 supplies owner-side and idle-heartbeat OS bounds.

## Ownership and public entry points

Provision an unused initialized session root, exact identity, signed authority and actual
configured components externally. Pass root/identity to the dispatcher; do not acquire a
caller-thread lease. One dedicated worker acquires, uses and closes the existing thread-bound
lease. The original fork/thread/identity/used-state checks remain intact. All strategy, feed,
broker, settlement, heartbeat, cancellation and snapshot operations run on that owner.

A separate watchdog only reads current controls/time/configuration and sets a sticky fence.
It never borrows the lease or mutates the broker. A capacity-one command queue and a
nonblocking caller-request lock refuse additional concurrent commands. No reset, used-root
adoption, permission writer, arbitrary tick/order or approval entry point is introduced.

- `dispatch(action, *args)` allows only process, assess, decide and execute_quote, retaining
  FreshPaperSession's inputs. Existing snapshots must match the action's exact logical sample.
- `decide(snapshot_factory)` runs a trusted feature builder on the owner with that exact sample,
  then invokes the bound strategy. This allows an advancing real UTC source without requiring
  the caller to guess the worker's future timestamp. The builder remains a trusted input;
  this does not qualify full captured-history-to-feature availability or promotion provenance.
- `status()` returns in-memory fence/reason, owner/watchdog liveness, active-action and separate
  cancellation-confirmed/error diagnostics. It requires no lease, clock or storage read.
- `snapshot()` is a bounded queued owner query, available after fencing while the owner lives.
  `pulse()` explicitly requests a control/time probe and optional owner maintenance; the
  automatic watchdog runs without market traffic. Manual pulse/control I/O is synchronous;
  the caller action timeout does not preempt a manual diagnostic's underlying storage call.
- `close()` fences admission, signals shutdown and joins each thread with the configured bound.
  It returns false while a stalled owner remains alive. It cannot steal/close that owner's
  lease. The owner cancels/closes on return; a process crash leaves used-state recovery blocked.

Construction and action waits are bounded. Bootstrap timeout reports possible partial state
and requests shutdown; a still-blocked owner may retain its lease until the underlying call
returns. Never interpret an exception or a false close result as completed cancellation.

## Time and authority contract

Require explicit positive action_timeout and heartbeat_interval, with interval strictly
below timeout and bounds within the platform's Event.wait capacity. No operational interval
or financial limit is selected by this component. Timing bounds and clock provisioning are
trusted bootstrap inputs in this slice; signing/attesting that bootstrap and durable actual-
time receipts remain open. Existing signed strategy/risk/sizing/data and broker bindings
continue to be checked against actual components. These operational inputs do not replace
or weaken a signed risk limit.

Each owner action gets a fixed logical UTC sample for the existing feed/broker equality
contract. Before permission/effects, independently read current UTC and monotonic time,
reject regression/nonfinite/bool monotonic values, enforce the original action deadline and
require a recent successful watchdog heartbeat. Regular heartbeats never renew an active
action's deadline. Re-read after potentially slow control/source I/O and check the copied
current grant's valid-from/expiry window again before returning permission.

Read-only authority views retain the same root/key, authorization/session, role hashes and
external minimum control receipt. Keep separate monotonic-clock views for the logical owner
and each physical-time reader; otherwise a fresh watchdog sample would falsely make the
owner's earlier fixed logical sample look like clock regression. No grant, signature, anchor
or rollback check is removed. The shared control lock remains held by existing action
permits; a STOP writer can wait behind a bounded protected action. An attempted but uncommitted
STOP is not a committed control record. Provisioning/coherent rollback/stop-delivery policy
still needs operating qualification.

At final submission, before and after durable broker INTENT, and immediately before each
fill's ledger booking, check the fence/deadline/current physical-time authority again. Check
actual-time bar health and current captured quote/book/mark eligibility as well, so a quote
fresh at the cycle sample cannot silently age past policy before an effect. During an
in-progress transaction, this is an owner-only read of captured feed state, without treating
the intentionally advancing broker head as an outside mutation. All subsequent portfolio
booking still follows the original durable broker/settlement path. Numeric and fee policies
are unchanged; the read-only TTL-due query uses the existing exact Decimal microsecond
comparison and strict greater-than expiry boundary.

Physical clocks remain trusted sources. UTC freezing/lying, source calibration, process
scheduling starvation and OS isolation are not independently attested. Broker/feed event
records retain the logical processing sample; this slice does not add a full durable record
of every actual physical-time check or complete feature/risk/veto/no-trade provenance.

## Independent heartbeat and stalled work

The watchdog checks current STOP/revocation/expiry, artifacts, clock health, heartbeat gap and
active-action age independently of feed events. The owner periodically checks TTL and only
writes a heartbeat if expiration is due. Normal no-op pulses do not grow durable histories.
A committed denial or read failure fences every future new-risk admission. The idle owner
performs safety-only cancellation of all known pending orders. Unresolved submissions or
uncertain/corrupt evidence refuse cancellation confirmation.

If strategy/control/storage work stalls, the caller's real bounded wait also fences the
session even if injected time is frozen. Late workers recheck the fence before continuing.
A watchdog fence cannot mutate through a busy writer: cancellation remains false until the
owner finishes and confirms terminal outcomes. No queued or later action can reopen risk.
Failure during/after a durable intent preserves incomplete evidence and poisons the existing
component; do not relabel it as zero effects or confirmed cancellation. In particular, a
slow intent write or cost calculation cannot authorize a subsequent submission/fill merely
because it began before expiry.

Python cannot forcibly interrupt an in-progress filesystem/critical primitive safely. An
effect already underway when a timeout is observed can remain uncertain. Permanently stuck
owners, blocked control writers and process-wide scheduling failures need external process/
operator supervision and real filesystem/power-loss qualification. Fencing is not proof of
completed cleanup or a hard real-time stop latency.

## Acceptance and next experiment

Tests cover sampled end-to-end strategy/risk/sizing/fills; advancing UTC with a sampled
feature factory; duplicate liquidity; idle STOP/revocation/expiry and strict TTL without
quotes; no-op journal conservation; stalled strategy/control reads; real caller timeout
with frozen injected time; heartbeat gaps and action deadlines; clock regressions/types;
control read/configuration failures; expiry after slow control/intent/cost work; actual-time
feed staleness; cancellation uncertainty; concurrent admission; owner-only lease access;
close during a stall; and used-session restart refusal. Existing fresh-process and SIGKILL
lower-component recovery tests run in the configured full/focused suites. No new real provider,
operator session or machine power-loss boundary was exercised. See remediation progress for
commands, counts, scope and the cumulative delta.

Next experiment: persist/reconstruct observed peak/latch/rate and physical dispatch-policy/
window receipts in a bounded read-only recovery contract. Keep used-session reopening blocked.
Stop if recovered memory lowers risk constraints, a late/fenced action creates new risk,
replay duplicates effects, or incomplete evidence produces execution permission. Full feature
composition, trusted bootstrap/time, operational capacity, external stall supervision,
coherent rollback and any execution restart policy remain open.
