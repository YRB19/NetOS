# Observed risk memory and dispatch receipts (ADR-49)

`PaperDispatcher` records bounded action INTENT/EFFECT pairs in
`paper-risk-memory.json`. `inspect_risk_memory` reconstructs immutable evidence under the
existing exclusive recovery guard and a shared signed-control lock. It returns no broker,
lease, permission writer or execution capability. Used-session reopening stays blocked.

**ADR-50 follow-up:** the optional signed captured-feature policy now adds local source
availability and complete successful-cycle candidate/risk/sizing/no-trade reconstruction.
See [the decision provenance contract](paper-decision-provenance.md). The feature/decision
omissions below describe ADR-49's historical scope; source-specific provider/finalization
qualification, clock attestation and execution reopening remain open.

## Provisioning and capture

Derive `dispatcher_policy(action_timeout, heartbeat_interval)` before signing the actual
components with `bind_paper_configuration(..., dispatch_policy=policy)`. The data role now
binds the explicit timing bounds and dispatcher/session/risk-journal source fingerprints.
The dispatcher derives the policy again from its actual bounds and refuses a mismatch.
Older grants lacking this policy cannot silently authorize the new dispatcher. Direct
FreshPaperSession retains its earlier sampled-clock API and is outside this durable wrapper.
No production timing or financial threshold is selected here.

After fresh broker/settlement/feed bootstrap, create an empty risk journal on the owner
thread. Refuse existing evidence. Before an action or feature factory can run, atomically
write and fsync its intent with the current risk memory and all three journal heads. Buffer
events during the action, then persist and fsync the effect before returning success.
Every event includes those heads; physical checks can legitimately observe a pending broker
or feed INTENT. State observations require completed, mutually reconciled prefixes.

Record eligible observed equity after feed captures with exposure, before candidate risk,
and before/after quote execution. Record actual rate-window pruning, submission timestamps
and final signed-universe memory. Record each successful owner dispatch check's fixed
logical sample, fresh pre/post-control UTC and monotonic reads, instrument scope and copied
signed authorization window/head/key identity. Independent no-op watchdog polls do not grow
the journal. TTL reconciliation and confirmed cancellation get action pairs when performed.

The peak covers eligible observations made by this component; it is not a continuously
observed market maximum. A crash after any effects but before risk commit leaves an open
intent. Do not infer zero effects or synthesize a successful commit during recovery.

## Inspection contract

Supply the exact identity/configuration, original request objects, actual configured
components, a fresh mapper, the signed authority and externally retained minimum heads for
broker, settlement, feed and risk histories. `snapshot()` exposes `risk_head` and
`risk_evidence_complete`; a false completeness flag is not an acknowledged complete history.
Retain receipts outside the writable ledger under the existing operator trust boundary.

The inspector first reconstructs fresh broker, lifecycle, portfolio, feed, quality and
consumed-quote state. It verifies the complete signed control history, including histories
currently ending in STOP/revocation, without issuing a current execution permit. It then:

- Checks strict risk schema, bounded hash chain, paired effects, all external anchors and
  monotonic cross-journal heads. Require a fresh-composition origin and complete final
  coverage of all three other histories.
- Replays broker and feed prefixes independently to derive captured reference marks and
  ledger equity at each valuation; reconcile the corresponding portfolio and pending scope.
  Derive peak and drawdown latch with the actual bound risk engine. Reject a checkpoint
  that differs from those derived events.
- Reconstructs the rate list using the configured rolling window and lifecycle-bound
  submissions. Require coverage of all broker placements; derive final universe membership
  and version from signed scope. Check required capture/execution valuation coverage.
- Checks physical receipt types/order, per-action original deadline, signed scope/window/
  control-head/key identity, and non-regressing physical checks/control sequence. These are
  recorded trusted-clock observations, not independently attested physical times.

Return frozen peak/latch/rate values, canonical immutable universe/policy/receipt bytes,
four heads and an evidence digest, with `execution_reopen_allowed=False`. Inspection does
not change any evidence, clear a latch or used-root marker, execute replayed orders on a
live broker, or install recovered state into a running session.

## Failure and capacity

Allow at most 512 records (256 action pairs), 256 events per action, 1 MiB per record and
16 MiB per file. Reserve capacity for both action records before starting; bound the event
buffer to half a record. Refuse capacity exhaustion without pruning or rotating evidence.
The reader rejects duplicate fields, corrupt chains, symlinks, FIFOs, nonregular files,
oversized input and incomplete pairs. Outside changes or rollback poison the writer.

A risk write/event/capacity failure fences future risk. The owner can still attempt
safety-only cancellation through the existing accounting path when risk evidence is
poisoned or its next intent cannot be written. Such cleanup cannot repair risk completeness.
Cancellation remains separately confirmed or uncertain. Lower-level read-only accounting
inspection remains available when its own evidence is complete.

## Evidence limits and next experiment

Acceptance uses temporary TEST-ONLY signatures, injected clocks and synthetic prices. It
includes independent fresh-object replay, a new Python inspector process and SIGKILL after
decision effects but before risk commit. See remediation progress for exact verification.
No provider session, machine power loss, distributed filesystem, throughput qualification,
clock calibration or operating limit approval follows from these tests.

Retained local receipts detect suffix rollback relative to those receipts. Coherent rollback
of every ledger/control root and trusted external receipt remains an operator/OS trust issue.
Python reflection, trusted feature factories, clock sources and process isolation are not
attested. This journal does not reproduce feature construction, every candidate, veto,
no-trade rationale or the full risk/sizing decision trace. Used-session execution cannot
resume merely because observed memory was reconstructed.

Next experiment: bind captured-history feature/source availability to a bounded complete
candidate/risk/sizing/no-trade decision trace, still in fresh synthetic sessions. Stop if a
late/revised input changes an already committed decision, a veto disappears, replay creates
an execution effect, or incomplete provenance yields permission. Keep external operating
qualification and any used-session reopening as separate gated work.
