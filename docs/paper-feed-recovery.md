# Paper feed evidence and offline reconstruction (ADR-45)

`PaperFeedCoordinator` composes the existing feed pipeline, quality engine, transport
supervisor and ADR-43 settlement coordinator. It adds durable feed evidence and exact
broker-tick admission bindings. It is an opt-in India/INR private-paper component, with
no startup/reopening API, provider connection or strategy loop.

## New-ledger API

Construct a new unused `DurablePaperBroker`, then `PaperSettlementCoordinator`, then:

```python
feed = PaperFeedCoordinator(
    settlement,
    mapper,
    mapper_fingerprint=explicit_sha256,
    quality_policy=explicit_quality_policy,
    max_silence=explicit_transport_bound,
)
feed.assess(observation, now=trusted_utc)  # bar quality; never makes an execution book
feed.process(frame_or_transport_event, now=trusted_utc)
result = feed.execute_quote(instrument_id, now=trusted_utc)
```

Require initialization before broker use and while settlement contains only its opening
checkpoint. Construct fresh quality/supervisor/pipeline instances. Mark ownership DIRTY
before feed evidence can change, even with no broker order yet. Refuse existing evidence;
no attach, reset, repair, rollover or used-session construction is provided.

Configuration binds the actual quality policy, supervisor silence bound, mapper type/
provider/fingerprint and broker execution-quote policy. The mapper fingerprint is a
caller-declared artifact identity, not independent proof of its source/configuration.
Replaying every historical mapper output detects changed historical behavior even if
the caller repeats a false fingerprint. Binding actual strategy/risk/sizing/data artifacts
to the signed authority's opaque hashes remains a separate gate.

`process` handles raw FeedFrame and TransportEvent inputs through the existing pipeline.
Every mapped quote must name the exact provider, `run_id:seq` source reference and SHA-256
of its frame bytes. Preserve raw input, mapping results, quote coverage, transport events
and sticky failures. `assess` records original bar identity/revision decisions, counts,
latest event/usable times and quality feed-gap history. Record invalid/nonfinite source
prices as exact float tags and their rejected quality decisions; never replace them with
zero. Processing times must be aware UTC and monotonic. Future source receipt/ingestion
and mapper failures poison the feed component rather than enabling execution.

## Readiness, consumption and authority

`execute_quote` selects the current canonical quote for the requested instrument. Require
transport/per-required-instrument quote readiness, then run the existing execution-quote
policy, including independent receive, last-trade and book times. A live socket or fresh
receipt is insufficient evidence of a current executable book. Bar quality health and
quote readiness are separate diagnostics; no candle finalization or feature availability
is inferred here. A complete candidate/risk/sizing/feed runtime is still open.

Record blocked eligibility results without calling the broker. Eligible quotes go through
the existing signed durable broker and settlement path. `FeedExecution.feed_eligible`
describes market-data eligibility only: a current STOP/expiry may still produce a recorded
HALT and no fill. It does not attest current authority. Pending-risk queries remain on
the settlement/accounting view and require explicit current marks under ADR-44.

The broker remains the owner of consumed liquidity content, source/frame aliases,
book-time ordering and duplicate counters. Preserve these exact replay guards through
broker reconstruction. Metadata redelivery cannot create another fill. Conflicting packet
aliases remain conflicts. Existing raw broker and in-memory APIs retain their contracts;
this opt-in component is not enforcement of a complete application startup gate.

## Journal contract

`paper-feed.json` contains a versioned identity/configuration header and alternating
hash-linked INTENT/EFFECT records. Fsync input intent before mapping, quality assessment
or execution; fsync the effect before returning success. Require atomic file replacement
and mandatory directory fsync. Each step binds pre/post feed-state hashes, exact typed
input/result, processing time, intent digest and both broker/settlement heads.

Limit storage to 16 MiB, 512 records (256 operations), 1 MiB per record and 1 MiB for the
opening configuration. Reserve two record slots and effect space before an operation.
Never prune or silently initialize missing files. Re-read expected history and state
before each step; observed rollback/outside feed mutation poisons the component. Refuse
outside broker TICK actions. Other coordinated order/cancel/heartbeat actions can occur
between feed steps, and each next feed step anchors their latest settled head.

Readers reject duplicate JSON fields, symlinks, FIFO/nonregular storage, excess size,
invalid chains/configurations and required-head rollback. Exact typed decoding whitelists
feed inputs; canonical configuration/result comparisons distinguish `false` from `0`.
Decoding never unpickles or imports an arbitrary stored type. Finite execution
money keeps Decimal tags. Failed/uncertain appends poison feed processing. Storage
exhaustion can block cleanup operations elsewhere in the existing composition too.
This bounded whole-file implementation is not an operational throughput qualification.

## Joint inspection

`inspect_feed_recovery(...)` requires original sizing requests, the expected rule version,
the same explicit mapper/quality/supervisor configuration and externally retained broker,
settlement and feed head receipts. One exclusive recovery guard spans all three reads.
First replay a fresh broker and jointly reconstruct lifecycle/portfolio accounting; then
construct fresh feed components and replay every complete feed pair.

Require exact pre-state, mapped result, quality decision and post-state agreement. Verify
monotonic cross-history anchors and require each settlement head to name the corresponding
broker head. Each eligible execution must span exactly one matching broker TICK or HALT;
compare the exact admitted tick/time and recorded fill result. Every broker TICK must have
exactly corresponding feed evidence. Reject unpaired intents, missing admissions or
foreign/regressed anchors. Historical admission receipts are reconstructed evidence,
not independent signature verification or current permission.

Return `RecoveredFeedView`: copied `snapshot(now=...)`, diagnostic
`quote_replay_status(quote, now=...)`, the read-only `accounting` view and the feed head.
`UNSEEN` means no consumed identity was found, not that execution is allowed; other
quality, ordering, risk and authority checks remain mandatory. Snapshots retain consumed
identities/aliases/latest book times and distinguish current-age readiness from historical
state. The view has no process/execute/reset methods and always keeps
`execution_reopen_allowed=False`. Inspection writes no source evidence, grants no lease
and clears no halt. Views are point-in-time evidence, not ongoing filesystem monitoring.

An incomplete feed intent refuses feed reconstruction even when a broker effect can be
financially settled. ADR-43 accounting inspection remains available independently; it
does not repair feed evidence or permit restarting. Trusted external receipts are needed
to detect rollback beyond the observed live head. Stale receipts plus coherent filesystem
rollback remain undetectable; roots, clocks, keys and OS isolation remain trusted inputs.

## Acceptance and next gate

Unit/contract and synthetic integration tests cover duplicate/revised/late/invalid bars,
transport disconnect/reconnect/sticky failure, receipt versus book age, STOP during a
partial fill, duplicate/conflicting packet delivery, exact raw-frame binding, changed
mapper/config behavior, corrupt/nonregular/oversized evidence, rollback, outside ticks,
write/fsync/capacity failures, clock boundaries and the restart barrier.

Five actual SIGKILL boundaries (quality effect, frame effect, execute intent, broker fill,
execute effect) each run two fresh inspector processes. Complete histories reconstruct
identically, preserve pending BUY quantities and diagnose consumed liquidity. Incomplete
feed intents refuse recovery while accounting preserves original fills/approvals and
ordinary ownership remains blocked. These are offline synthetic component checks, not
provider sessions, power-loss tests or economic evidence.

Next bind actual strategy/risk/sizing/feed artifacts to current signed authority and define
an explicit startup reconciliation verdict covering all recovered evidence and pending
risk. Stop if changed configuration or current STOP permits new risk, replay replenishes
liquidity, or incomplete recovery produces an execution capability. Session reopening,
trusted provisioning/scheduling, operational capacity and full runner qualification remain
open. No lane or paid service is qualified by this component.

## Follow-up — ADR-46

`paper-startup-reconciliation.md` now derives mapper/feed and signed role bindings from actual
component artifacts and checks current authority plus all three recovered histories under
ledger/control locks. This supersedes the earlier open artifact-derivation/startup-verdict
items for that opt-in read-only gate. No used-session reopening or execution capability is
introduced; trusted clock/roots/receipts and full runtime qualification remain open.
