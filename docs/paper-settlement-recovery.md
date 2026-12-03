# Paper lifecycle and portfolio recovery

Implemented 2 December 2026 at starting HEAD `3340be0` (ADR-43). The opt-in
`PaperSettlementCoordinator` in `simulation/paper_settlement.py` combines lifecycle
and research-accounting checkpoints with the durable paper broker. Offline inspection
reconstructs all three. It returns accounting evidence and keeps execution reopening
blocked; feed/pending-risk recovery and a complete governed runner remain open.

## New-ledger composition

Supply a new unused `DurablePaperBroker`, an explicit expected risk-rule version and
an injected clock. Existing settlement evidence or prior broker activity refuses new
coordinator construction. The coordinator accepts already constructed OrderRequest and
RiskDecision objects; it never manufactures sizing requests or risk approvals. Existing
lifecycle approval checks enforce matching verdict, quantity, rule version and one approval
per logical order. Actual risk/sizing/feed config derivation from signed hashes remains
an external composition requirement; this component is not the full risk engine.

The component consumes the broker's execution boundary. It has no governance import,
operator signing API or permission writer. Research and lifecycle/accounting planes do
not gain imports into each other. Raw broker and existing checkpoint APIs are unchanged.

Use `submit`, `on_tick`, `heartbeat` and `cancel` through this coordinator. Before each
operation verify the live owner, exact observed settlement history and the expected
broker journal head. Outside broker mutations poison further coordinator execution;
they can be investigated through offline recovery rather than silently adopted live.
Queries return copied snapshots. An operation/checkpoint failure halts this instance;
storage restoration does not revive it.

## Combined checkpoint

`paper-settlement.json` stores a bounded hash-linked sequence of complete state records.
Each record includes the exact broker-journal head, risk-rule version, lifecycle snapshot
and portfolio snapshot. Initialization writes the empty lifecycle/portfolio pair before
any submission. A validated approval/key intent commits before the broker is called.
Acknowledged placement, ingested fills, portfolio effects and application receipts then
commit through the same atomic combined store.

Portfolio.apply_fill writes its candidate financial state and fill-id ledger before the
live portfolio adopts it. The combined record can therefore legitimately have a booked
portfolio fill whose lifecycle application receipt is pending. Inspection recognizes that
state and records the receipt without charging again. A missing receipt does not mean the
fill was financially absent. The lifecycle can also lag a completed broker action.

Every checkpoint requires atomic replacement, file fsync and mandatory directory fsync.
The live store retains immutable snapshot copies and refuses observed rollback/replacement.
Bounds are 16 MiB, 512 state records and 1 MiB per record. No pruning, repair, reset or
rollover exists; exhaustion blocks subsequent mutations, including cleanup. These are
synthetic component bounds, not a production capacity policy or latency qualification.
Retain `coordinator.head` and `broker.journal_head` as independent external receipts.

## Read-only joint reconstruction

Call `inspect_settlement_recovery` after owner release/death with both minimum-head
receipts, exact ledger identity/config/model, expected risk-rule version, clock and the
**original sizing requests** keyed by idempotency key. Requests are mandatory independent
inputs; the inspector does not synthesize them from broker keys or snapshot claims.

Hold one exclusive recovery guard across broker replay and settlement inspection. Verify
both bounded histories, required anchors and every checkpoint's broker-head membership.
Restore the latest canonical lifecycle snapshot and independently replay the portfolio
snapshot. Then cross-check:

- One consumed approval per matching request; no missing or extra approval bindings.
- Every broker order has a matching original lifecycle intent. No foreign key adoption.
- Existing lifecycle fills match actual broker order, quantity, price, six fee components,
  total fees, schedule, fingerprint and fill/order identities.
- Existing portfolio entries form a prefix of the broker's actual execution chronology
  and match its economics. Lifecycle application receipts must be backed by portfolio fills.

Look up uncertain submissions and replay fills/terminal evidence through the existing
lifecycle API, never resending an order. Preserve existing halts and require operator
resolution for still-unresolved/quarantined state. Apply missing portfolio effects in
actual execution order and mark their lifecycle receipts. Finally compare cash, positions,
cost basis and lifecycle state/filled quantity against broker evidence.

Actual execution order matters: the standard broker fill query groups by order. A buy
part-fill, later sell, then another buy part-fill must settle in that chronological order;
grouping both buys first can change average cost and realized P&L. `execution_fills()`
uses the broker's recorded paper-fill sequence, with identity/uniqueness checks.

The result exposes copied lifecycle/portfolio snapshots, approval bindings and original
fills. `accounting_reconciled` concerns those checks only; `execution_reopen_allowed` is
false. Inspection writes no source evidence, clears no halt, grants no lease and returns
no active coordinator. Repeated fresh inspection cannot duplicate a financial effect.

## Acceptance and remaining gates

Actual child processes are SIGKILLed after approval intent, broker acceptance, broker
fill, lifecycle fill checkpoint, portfolio checkpoint and application receipt. Separate
fresh processes reconstruct each case twice. Other tests cover stop during partial fill,
write failures before/after replacement, strict directory-fsync failure, approval reuse,
foreign orders/economics, missing originals, wrong rule version, exact execution order,
known rollback and malformed/symlink/FIFO/oversized evidence.

Next recover feed-quality/event state and pending risk, bind all actual configuration and
receipts, then design an explicit current-authority reconciliation gate before any reopening.
Historical approvals/receipts are preserved evidence, not current trading permission.
A stale receipt plus coherent rollback remains undetectable. Trusted account/root mapping,
OS/key/clock isolation, stop-delivery failure handling, scheduling, real power loss and
distributed filesystem behavior remain unqualified. No provider, real operator grant,
operating session or paid-service release was installed by these synthetic tests.

## ADR-44 extension — pending reservations (2 December 2026)

Joint live/recovered views now expose `pending_reservations(...)` using explicit current
reference marks, evaluation time and maximum age. Rebuild unfilled BUY cash/exposure and
SELL share encumbrance from reconciled original orders; retain heads, consumed approvals
and halts. Refuse incomplete or underfunded evidence. This adds no recovery writer or
reopening permission. See `paper-pending-reservations.md`; feed-state recovery remains open.

## ADR-45 extension — joint feed inspection (2 December 2026)

`PaperFeedCoordinator` now journals quality/transport/mapping and exact broker tick admission
evidence around this component. `inspect_feed_recovery` holds one exclusive guard across
broker, settlement and feed histories, using the same settlement reconstruction helper.
Retain settlement-history heads for strict cross-journal anchor checks. Incomplete feed
intents refuse feed recovery; accounting inspection remains independently available.
See `paper-feed-recovery.md`. Actual artifact-to-authority configuration binding and a
current-authority startup/reopening gate remain open. No execution capability is returned.
