# Audit remediation progress

Date: 24 November 2026. Starting HEAD: `ee7a796354491f69fd097343c3d0002e375e1a50`,
with the owner's existing uncommitted Slice 13C changes and audit documents preserved.
This is the first implementation batch from `audit-reconciliation-and-plan.md`.

## Scope and status

Implemented the five reproduced evidence-integrity defects below. This is **not completion
of the entire Phase 1**, a paper-readiness approval, or authorization for paid release.
No risk-limit choices, AI economic influence, live order calls, dependency-policy changes,
or customer service features were added. Work remains uncommitted for review.

| Finding | Implementation | Regression evidence |
|---|---|---|
| F12 execution replay bypass | Both harnesses use one replay-selection and availability-aware identity contract. An unavailable bar cannot create its event-time cycle. The selected replay supplies features, fills and marks. No-ledger runs explicitly report unverifiable source availability. | Public execution entry point with all observations unavailable; poisoned latest revisions; economic-path equality; changed availability changes identity. |
| F07 holdout reset | Identical declarations are idempotent; boundary changes fail. Exposure and its original reason persist. Operations reload current state so sequential stale handles do not overwrite exposure. Windows use closed boundaries, matching evaluation windows. | Redeclaration, reopen, stale handles, changed windows, adjacent boundaries, lane isolation and interrupted replacement. |
| F10 correction chronology | Shared writer/reader semantic validation enforces UTC and monotonic event times, creation/input chronology, immutable forecast/evaluation identity, and no resurrection after invalidation/rejection. Nested inputs are copied into committed state. | Future-created corrections, backdating across restart, frozen-field changes, mutable input dictionaries, valid amendments, and hash-valid but semantically invalid legacy entries. |
| F05 late revisions | Every new revision passes delivery-lag validation before it can become usable or refresh instrument freshness. Late rows remain stored with their rejection verdict. | Late revisions after accepted and rejected originals; stored history retains the original usable value. |
| F06 traffic/readiness confusion | `FeedSupervisor` continues to measure transport liveness. `FeedPipeline.usable` requires an explicit policy and valid, fresh, regular-session quotes for every required instrument. Reconnect clears coverage; malformed traffic does not refresh prices. | Missing/invalid/wrong-lane quotes, per-instrument silence, malformed frames, mapper exceptions, reconnect, unknown/closed sessions and future receipt times. |

Holdout snapshots and per-market protocol freezes now use a shared atomic JSON replacement
helper with file flush/fsync and best-effort directory fsync. This prevents torn snapshots;
it does not implement concurrent-writer exclusion or independent timestamp attestation.

## Compatibility and evidence boundaries

- New runs use `research-harness-v2` / `simulation-pipeline-v2`. Historical artifacts and
  their IDs were not rewritten. The legacy fixture test now checks byte-identical
  deserialize/serialize round trips directly; an additional test retains the original
  no-ledger decision comparison under a test-only legacy identity version.
- Point-in-time replay remains a **bar-clock** model: a delayed bar does not retroactively
  create a decision at its event time. A later eligible cycle may see it; this change is
  not an arrival-clock live runner or a justification for filling at a past bar open.
- Quote readiness checks receipt age and validity. Last-trade time is not treated as an
  order-book update time. Executable-book freshness and the broker conversion boundary
  remain F03 / Phase 2 work. Candles are not silently finalized or ingested as usable bars.
- Existing hash-valid prediction files with impossible chronology now fail verification.
  They are not silently repaired or granted valid evidence status. No historical file
  was migrated. Publication receipts and independent time evidence remain necessary.
- The November 20 audit report, source manifest, stored probe results and original diagnostic
  script remain historical evidence. Some original defect probes now raise because the
  unsafe operation is rejected. Run `pytest tests/remediation` for acceptance regressions.

## Verification

Tests were written before the fixes: the initial batch produced **41 failures and one
passing control**. Additional chronology/coverage checks brought the new regression suite
to **48 passing tests**. The related existing suites passed **252 tests and 11 subtests**.

| Command | Result |
|---|---|
| `.venv/bin/python -m pytest -q` | **1,354 passed; 115 subtests passed**, 91.91 seconds |
| `.venv/bin/python -m pytest -q tests/remediation` | **48 passed** |
| Three configured frontend Node suites | **43 passed**, no failures/skips |
| `.venv/bin/python scripts/check_import_graph.py` | **0 violations** |
| `.venv/bin/python -m mypy domain shared` | **Passed, 43 source files**; this is the existing narrow type-check scope |
| Ruff check and format check of new tests/helpers and `feed_pipeline.py` | **Passed**, 9 files formatted |
| Repository-wide `ruff check .` | **Still fails:** 1,749 findings, including 1,617 E501 line-length findings |
| Repository-wide `ruff format --check .` | **Still fails:** 84 files need formatting; 319 already formatted |
| `git diff --check` | **Passed** |

The first full-suite attempt found one compatibility-test failure: it compared current
v2-generated IDs to the frozen v1 fixture. The correction split historical round-trip
compatibility from legacy identity-pinned behavior. The fixture bytes were preserved;
both checks and the subsequent full suite passed. An initial shell result wrapper also
used zsh's reserved `status` variable; the final run used a task-specific variable and
completed with exit code zero.

Runtime: Python 3.14.6, Node 20.20.2. CI's Python 3.12 environment was not reproduced.
No live provider/broker/model API call was made by this batch.

Compared lint diagnostics against the starting tracked code: no new lint findings were
introduced in the modified code. The 11 pre-existing Slice 13C source/doc/config files
covered by the November 20 manifest remain hash-identical to that snapshot.

## Reconciliation decisions

The product fork is resolved by the owner's earlier answer: planned paid buy/sell signals.
See `product-direction.md`. The existing executor retains its private-use restrictions;
this does not approve a public service or customer-account execution.

13A and 13B are committed **partial implementations**, not fully qualified operational
stages. 13C is existing uncommitted prototype work under review. README and roadmap now
reflect that distinction. Historical stage specifications and slice reports remain intact.

Do not infer that skill evidence can only ever be historical: sufficiently informative
prospective studies can also supply evidence. A short paper run of a monthly strategy
primarily tests operations and cannot support a credible edge claim by itself.

## Remaining work and next batch

1. Finish Phase 1: reconcile the older trial holdout registry with per-market exposure and
   establish independent protocol/forecast time evidence. A locally timestamped signed
   tag alone does not independently prove a pre-window freeze. Preserve existing exposure
   histories during any migration; do not claim confirmation from a new empty registry.
2. Phase 2: pending-order exposure/cash reservations, duplicate-liquidity protection,
   execution quote/session validity, heartbeat TTL, conflicting retry payloads and partial
   fill fee scope. These are still open; the paper broker is not ready for unattended use.
3. Phase 3: durable operator authority/stop and the complete tick-driven runner, single-writer
   ownership, bounded state and fresh-process recovery. Atomic file replacement is only
   one component of that recovery contract.
4. Mechanical track: package discovery/assets and clean-wheel installation, Python support
   and dependency locking, repository-wide lint baseline, broader typing/CI and safe export/
   secret scanning. The current Python support and line-length configuration were retained.
5. External gates: provider-side credential rotation identified by Claude; use-rights and
   active-session qualification; history/universe/corporate-action data procurement; and
   the paid-signal compliance assessment. No provider approval or rotation is claimed here.

The changes apply directly to the working checkout. No baseline commit/tag, delta archive,
credential operation, provider message, production deployment or paid release was made.
