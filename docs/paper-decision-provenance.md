# Captured-observation features and decision traces (ADR-50)

The opt-in captured-feature path builds features inside the owner session from the checked
feed-journal prefix and records every candidate, risk evaluation, sizing result and final
submission/no-trade outcome. `inspect_risk_memory` independently reconstructs those traces.
Inspection returns immutable evidence, never execution permission or a used-session lease.

## Configuration and entry points

Supply a concrete `CapturedFeaturePolicy(kind, staleness_threshold, max_observations,
momentum=None)` when deriving/signing actual configuration. Kind is `context` or `momentum`;
choose an explicit positive staleness threshold and observation cap from 1 through 256.
Momentum requires an explicit valid existing MomentumConfig; its feature identity must
match the strategy's configuration. No production threshold or trading style is selected.

The signed data artifact binds the policy, source fingerprints for the feature builders,
calendar/staleness helpers and canonical models, and the decision replay/capping code.
Changing these configured components cannot reuse the old grant. Current read-only startup
reconciliation accepts the actual dispatch and feature policies without authorizing reuse.

Use `PaperDispatcher.decide_captured()` or its queued `dispatch("decide")` equivalent. With
this policy configured, caller snapshots and arbitrary snapshot factories are refused.
The feature builder receives the current signed universe and exact owner logical sample.
Existing per-action physical-time checks, risk/sizing, pending reservations, durable
settlement, consumed liquidity and STOP/TTL behavior remain enforced.

Legacy sessions without a captured-feature policy retain their prior snapshot/factory
contract. Their observed-risk inspection reports `feature_provenance_qualified=False` and
no decision traces. Do not label that compatibility path qualified source provenance.
Direct FreshPaperSession is still outside the dispatcher's durable action-pair wrapper.

## Source history and availability

Consume only journaled canonical LiveObservation assessments with quality verdict ACCEPTED,
CORRECTION_ACCEPTED or OUT_OF_ORDER. Quotes and provider candles are never synthesized into
bars. Require event, availability, ingestion, publication (when present) and local capture/
processing time to be at or before the decision. Record every accepted input's feed sequence,
exact input digest, observation hash and verdict. Retain the entire bounded prefix; refuse
capacity exhaustion without pruning. Duplicate/rejected/late revisions do not enter features.

For each instrument/event, select the latest accepted revision in that prefix. Refuse
ambiguous same-event observations from different provider/venue identities. Project the
selected canonical OHLCV observations into existing MarketData and context/momentum builders.
Record the selected source hashes, exact snapshots, content-derived data versions, source
references, feature values and attributable missing/stale fields. A later accepted revision
can change a later cycle; it cannot replace an earlier cycle's committed source prefix.

This proves what the local component saw and used. Availability/publication fields and
clock sources remain trusted declarations. It does not attest when a provider finalized a
bar, procure long-term corporate-action history, establish data rights or qualify an
operating market feed. Actual provider-to-canonical normalization/finalization and history
provenance still need source-specific acceptance evidence. Test prices/history are synthetic.

## Trace and independent reconstruction

The existing bounded risk journal writes action INTENT before feature/strategy work and
EFFECT before acknowledging success. Within a successful captured decision action record:

1. FEATURES: exact captured-input provenance and snapshots, before strategy invocation.
2. CANDIDATES: the complete ordered strategy output, including HOLD and empty output.
3. EVALUATION for every candidate: complete risk context, every risk check/verdict/reason,
   signed quantity cap when approved, sizing inputs/result/reason or explicit absent sizing
   after a risk veto. Record this before a submission can occur.
4. Existing submission events link sized request/approval to exact settlement and broker
   heads. DECISIONS closes the complete ordered outcomes, including no order and duplicate
   not resent. Lifecycle detail remains in the anchored settlement history.

The read-only inspector retains the ledger/control locks and validates all four histories
and external minimum receipts first. Rebuild features from each action's verified feed
prefix and run the actual bound strategy on those snapshots and prior universe. Independently
derive portfolio, current captured marks, pending reservations, peak/latch/rate context and
signed scope from broker/settlement/feed prefixes. Re-run risk, the same signed approval cap
and sizing, comparing exact typed evidence. Original request objects must match the sized
request. Verify every candidate has one evaluation and every executable result has its
submission link; reject missing feature, candidate, veto, sizing or final outcome evidence.

Return immutable canonical `decision_traces` bytes and `feature_provenance_qualified=True`
only when the configured captured path's completed decision traces all reconstruct. Keep
`execution_reopen_allowed=False`. Use action sequence and candidate position when indexing
evaluations: logical retries may intentionally reuse candidate/approval identities while
recording a later reservation/rate context and a duplicate-not-resent outcome.

The strategy must reproduce its output from the recorded inputs. Stateful, nondeterministic
or externally dependent custom strategies can fail reconstruction; no execution capability
is created by running the verifier. Tested baseline paths are Tier-1 context and Tier-2
momentum, including missing momentum history and two synthetic observation periods.

## Failure and bounds

All ADR-49 limits remain: 512 action records, 256 buffered events/action, 1 MiB/record,
16 MiB/file, with reservation of both records before starting. Feature history adds its
explicit observation cap and no rotation/pruning. An oversized feature/candidate/trace event
or evidence-write failure fences new risk. The owner may still cancel known pending orders
through intact accounting. Cleanup cannot create a missing risk effect or decision trace.

Interrupted or wrapper-denied cycles retain incomplete action evidence; they are not complete
no-trade decisions. A crash after broker effects but before risk commit can leave complete
lower accounting and an unresolved risk intent. Preserve uncertainty; never infer zero
effects, fabricate veto evidence, or reopen the used root.

## Evidence and next experiment

Synthetic acceptance covers revisions and availability, raw-input refusal, multiple
candidates with intervening reservations, veto retention, sizing no-trades, empty candidates,
stale/missing features, context/momentum reconstruction, partial fills and duplicate liquidity,
logical duplicate submissions, semantic tampering and capacity/evidence failures. Fresh Python
inspection reconstructs the trace; SIGKILL after decision effects leaves reconstruction
blocked. Current STOP permits read-only historical inspection without changing ledger bytes.
See remediation progress for exact commands/counts and cumulative delta.

Phase 3 remains PARTIALLY COMPLETE. Used-session reopening, coherent rollback of all trusted
roots/receipts, operator account/root mapping, external process supervision, operating
capacity/clock qualification and actual provider/history qualification remain open.

Next experiment: enforce an operator-owned account-to-ledger binding with externally retained
restart receipts. Keep used-session reopening blocked. Stop if another root can reset the
same account's risk state, two writers can claim the same binding, a rollback passes retained
receipts or incomplete evidence produces execution permission.
