# Durable paper actions and offline reconstruction

Implemented 2 December 2026 against HEAD `3340be0` (ADR-42). The opt-in
`DurablePaperBroker` builds on signed authority and the exclusive session lease.
It supplies durable broker-action evidence and read-only reconstruction. It does not
reopen sessions or restore the complete lifecycle/portfolio/feed runner.

## Composition and identity

`risk_execution/broker/adapters/durable_paper.py` supplies the broker and
`inspect_paper_recovery`; `risk_execution/broker/paper_journal.py` supplies the journal.
The configuration hash binds the governed broker hash, `durable-governed-paper-v1` and
`paper-intent-effect-journal-v1`. Existing in-memory-component grants do not authorize
this different configuration. Raw research adapters and `GovernedPaperBroker` remain
in-memory components; choosing them does not supply durability.

For a new unused ledger, derive its identity using
`DurablePaperBroker.session_identity(config, model, authority)`, explicitly initialize
`PaperSessionLease`, then `PaperExecutionJournal`, then acquire the lease and construct
it. Initialization holds the same exclusive lock, requires a FRESH marker and refuses
existing evidence. Construction never repairs a missing journal or attaches a newly empty
broker to a used stream. Initialization is not a startup reset.

## Intent, effect and failure boundaries

Each outer PLACE, TICK, HEARTBEAT, CANCEL or HALT action records:

1. An INTENT with exact typed input, pre-state hash, actual configuration hash and current
   permission receipt where applicable. Persist before execution.
2. The broker action, including nested heartbeat/cancellation calls and admission evidence.
3. A linked EFFECT with exact result, post-state hash, admission evidence and authority-denial
   reason. Persist before returning success.

Both writes use atomic replacement, file fsync and mandatory directory fsync. Failure
poisons the live journal; restoring storage does not revive it. `ExecutionDurabilityError`
inherits `BrokerError`, not the no-order-created `BrokerRequestError`. Its
`outcome_may_exist` flag distinguishes a failed intent write before this action from an
unacknowledged effect after execution. Original action exceptions also poison the journal
and leave an unmatched intent. No successful completion is invented. Produced reports
remain queryable. Fault-injection mutation hooks are disabled because they are not declared inputs.

Bounds: 16 MiB per journal, 2,048 records and 1 MiB per record. Intent admission reserves
its paired effect slot and byte budget; actual serialized size is checked on every write.
An oversized effect can still halt with an uncertain outcome. These are component bounds,
not an approved session size. There is no pruning, truncation, repair or rollover.
Capacity/failure blocks cancellation and heartbeat mutations too; reports remain readable.
Independent emergency handling and complete shutdown composition are open.

## Offline replay

Retain `broker.journal_head` in trusted external storage. After the owner releases/dies,
call `inspect_paper_recovery(root, identity, config, model, minimum_head=receipt)`.
Inspection excludes live owners without acquiring execution permission or resetting the
marker. Strict bounded reads reject missing/corrupt/duplicate/symlink/nonregular evidence
and missing required heads. A dangling intent is uncertain and is refused.

Replay complete pairs into a new raw paper engine with a whitelisted input decoder.
Money remains exact Decimal; floats preserve their binary values. Every result, pre/post
state and derived admission set must match. State includes exact order bindings,
acceptance times, transitions, fills, cash/cost basis, cumulative six-component fees,
consumed quotes/aliases/book clocks, expiry and duplicate counters. Finally recompute the
ledger from fills. This checks accounting, not an independent tariff.

`RecoveredPaperView` offers ledger/order/fill/admission queries and a state hash. Mutable
results are copied; there is no submission, tick, lease or reset interface. Inspection
leaves normal lease acquisition blocked. SIGKILL tests cover before intent, after intent,
after state mutation and after effect persistence, followed by a fresh inspector process.
They prove reconstruction/refusal, not resumption.

## Remaining limits

Next recover and reconcile lifecycle/approvals, portfolio/settlement, feed-quality/event
identities and pending risk before reopening can exist. Current authorization/STOP must
be checked at any future restart gate. Historical receipts are reconstructed from recorded
runtime permits; inspection does not independently reverify past operator signatures or
establish that replay is currently authorized.

Hashes detect observed/externally anchored changes, not coherent filesystem forgery.
A stale receipt plus coherent tail rollback remains undetectable. Receipt distribution,
canonical account/root mapping, OS/key/clock isolation, independent scheduling, full runtime
composition, real power loss and distributed-filesystem behavior remain open. Arbitrary
Python code can bypass composition through raw/private methods. No real key, grant,
provider connection, operational session or paid-service qualification was installed.

## Joint accounting update — 2 December 2026 (ADR-43)

`PaperSettlementCoordinator` now persists combined lifecycle/portfolio state linked to
these broker heads, and a read-only inspector rebuilds all three components. It requires
original sizing requests and preserves consumed approvals. `execution_fills()` exposes the
actual chronological sequence rather than the standard query's order grouping. One
recovery guard spans both histories. Reopening and feed/pending-risk recovery remain open;
see `paper-settlement-recovery.md`. The original broker-only inspector remains available.
