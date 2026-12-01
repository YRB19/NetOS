# Audit remediation progress

## 1 December 2026 — Phase 2 cumulative order-fee booking (F13)

Started at HEAD `8471928` with the earlier F04/F09 regressions and F09 working
changes preserved. F13 remains uncommitted. Historical audit inputs, original cost
schedules/calculator and the unrelated attestation whitespace edit were preserved.
Verification covers the working tree. No commit/push, provider, credential, deployment
or release operation was issued.

**Reproduced.** One 10,000-share intraday order at 100 charged 40 of brokerage
when filled in two halves instead of the declared 20 order cap. A separately versioned,
synthetic nonzero delivery-flat schedule reproduced repeated flat brokerage in the bar
broker. Both initial public-boundary regressions failed before implementation.

**Implemented.** Both brokers use `india-order-cumulative-components-v1` (ADR-39).
Sum exact executed turnover per order, calculate cumulative components with the unchanged
pinned India calculator and its paisa HALF_UP rule, then book only each component's
increase. All six components have explicit order scope under this simulation convention;
GST therefore tracks cumulative rounded brokerage/exchange/SEBI charges. No approximate
cumulative average price, unfilled request turnover or new production rates are used.

The accumulator commits only on successful booking. Cancellation, expiry, insufficient
cash/position, duplicate quotes and order retries add no fees. Each order keeps a separate
cap. Reports contain incremental charges; paper records match neutral components, retain
the policy, and record cumulative turnover/cost in charge notes. Neutral and legacy views
are cross-checked before booking. New bar config identities include the policy. Model
versions: `simulated-broker-v3` and `internal-paper-broker-v6`. Historical fixture bytes
remain unchanged; its compatibility test pins original identities and per-fill booking
through test-only hooks.

Verification (synthetic/offline):

- `.venv/bin/python -m pytest -q`: **1,608 passed + 115 subtests**, 94.73 seconds.
  The first full run passed 1,602 tests with one historical-identity compatibility failure;
  explicit test-only legacy config/booking pins resolved it. The final full run passed.
- `.venv/bin/python -m pytest -q tests/remediation`: **301 passed**, including **29**
  new fee-scope cases. Focused remediation/broker/fee/reconciliation/journal tests:
  **391 passed + 4 subtests**. Covers both sides/trade types, below/crossing/above cap,
  nonzero delivery-flat fees, tiny fills/rounding, changing prices, every intermediate
  bar-fill total, distinct orders, retries/replay, partial terminal orders, rejected
  neutral-cost checks and continued accrual, plus idempotent portfolio/lifecycle settlement.
- Import checker: **0 violations**. `mypy domain shared`: **45 files passed**.
  Established frontend Node tests: **43 passed**, no failures/skips.
- New helper/tests pass Ruff lint/format. No introduced tracked Python Ruff diagnostics
  against HEAD. Global Ruff still fails: **1,723 findings (1,592 E501)**. Global formatting:
  **85 need changes / 331 formatted**. `git diff --check` passes. Python **3.14.6**;
  no Python 3.12, clean-wheel, real broker/provider or fresh-process qualification.

**Status: PARTIALLY COMPLETE — Phase 2.** F13's declared order-booking component is
implemented. Production trading style, broker-specific tariff/rounding, daily/per-security
and delivery-debit charges remain unqualified. The policy does not support fee corrections
or rebates. Broker orders, fill history and fee accumulators remain in memory; recovery
must restore them together before further execution. No unattended session is qualified.

Next experiment: Phase 3 operator authority/stop. Prove that missing, mismatched, expired
or revoked session authorization blocks new risk, including after a restart, while valid
original fills can still reconcile during a stop. Stop if a queued order can bypass the
current authorization, a restarted process forgets a stop, or settlement duplicates an effect.
Independent heartbeat scheduling, single-writer ownership, bounded state, fresh-process
broker/feed/portfolio recovery and external data/compliance gates remain open.

Delivery: `/tmp/netos-remediation-8471928-f13-20261201.zip` is a root-relative cumulative
working-tree delta against starting commit `8471928`. No baseline tag exists in this
checkout; `DELTA-MANIFEST.json` identifies the exact untagged commit explicitly. No tag or history is invented. It includes earlier
uncommitted F04/F09 files as well as F13, and an empty `DELETIONS.txt` (no deletions).

## 1 December 2026 — Phase 2 order retry payload binding (F09)

Started and verified at HEAD `8471928`. F04 documentation is now committed there; its
34-test expiry file remains untracked. This batch's F09 changes remain uncommitted.
Preserved historical audit files, costs and the unrelated whitespace edit in
`shared/time/attestation.py`. No commit/push, provider, credential, deployment or release
operation was issued here. Verification covers the working tree, not a clean HEAD checkout.

**Reproduced.** Both broker and lifecycle returned duplicate success when quantity changed
from 10 to 20 under the same key. Both initial public-boundary regressions failed.

**Implemented.** Both boundaries compare the complete frozen request before duplicate
success: instrument, side, quantity, order type, price and risk-decision identity. Equal
numeric terms remain equal, without rounding or hash-only comparisons. Changed terms raise
typed `IdempotencyConflict`. The broker preserves original order/ledger/sequence and counts
conflicts separately. Known keys are checked before new-placement fault injection, including
after a lost response or terminal order. No numeric production policy changed.

Local lifecycle conflicts log/checkpoint a halt without resending or changing the trusted
original order, fills or submission status; legitimate later original fills still apply.
Exact duplicates validate their approval argument. A conflicting order already at the broker
persists distinct `IDEMPOTENCY_CONFLICT` submission status, halts and leaves broker identity
unbound. Later key-only events are quarantined; uncertain/restart lookup cannot adopt it.
Restore checks the supplied request's actual key too. Versions are `simulated-broker-v2`,
`internal-paper-broker-v5` and lifecycle snapshot V3 (reads V1/V2), per ADR-38. The historical
serialization fixture stays byte-for-byte unchanged, with a test-only broker identity pin.

Verification (synthetic/offline):

- `.venv/bin/python -m pytest -q`: **1,579 passed + 115 subtests**, 92.34 seconds.
  First run: 1,571 passed / one historical-identity fixture failed; pinning the original
  broker version only in that compatibility test resolved it. Final full run passed.
- `.venv/bin/python -m pytest -q tests/remediation`: **272 passed**, including **43** new
  retry regressions. Focused broker/lifecycle/provenance/journal/remediation checks:
  **180 passed + 5 subtests**. Covers changed terms, rejected/partial/filled/cancelled orders,
  exact retries, fault queues, lost responses, durable lifecycle incident restore, foreign
  event quarantine, continued valid original fills, wrong restore keys and V2 compatibility.
- Import checker: **0 violations**; `mypy domain shared`: **44 files passed**; established
  frontend Node tests: **43 passed**, no failures/skips.
- New retry tests pass Ruff lint/format; lifecycle file passes formatting. No introduced
  Ruff diagnostics in F09's modified tracked Python against HEAD. Global Ruff remains
  failing: **1,723 findings (1,592 E501)**. Global formatting: **85 need changes / 329
  formatted**, including the unrelated attestation whitespace edit. `git diff --check`
  passes. No clean-wheel, Python 3.12, real-provider/session or fresh-process qualification.

**Status: PARTIALLY COMPLETE — Phase 2.** F09's broker/lifecycle binding component is
implemented. Broker bindings and counters remain instance-local memory; lifecycle checkpoint
tests reconstruct the manager while retaining the broker, not broker/portfolio/feed state.
No multi-account registry, durable broker recovery, automatic conflict resolution or governed
session is claimed. Independent heartbeat scheduling, ownership and bounded state remain open.

Next experiment: F13, compare one fill versus fragmented fills under the same explicitly
chosen order-level fee policy. Stop if fragmentation changes a capped per-order fee, or if
the implementation must guess the trading style, fee scope or production brokerage schedule.
The governed tick-driven runner and paid-signal qualification remain separate open work.

## 1 December 2026 — Phase 2 global order expiry (F04)

Started on `57bb533` with F03 and earlier work preserved. Concurrent granular commits
arrived through `edb9747` during this run. `96179d0` includes the previously uncommitted
protocol-commitment helper. The broker commit `eeb713a` also captured the new heartbeat
implementation: its message says v3, but the file contains **`internal-paper-broker-v4`**.
The new F04 regression file and this final documentation update remain uncommitted.
Verification covers the working tree. This batch itself issued no commit/push, provider,
credential, deployment or release operation; historical audit/cost files are preserved.

**Reproduced.** Overdue orders stayed active when only another instrument quoted, when
the incoming quote was rejected, or when the injected clock advanced without any quote.
All three initial public-boundary regressions failed.

**Implemented.** `heartbeat(now)` validates monotonic aware time, normalizes it to UTC,
and sweeps every ACKNOWLEDGED/PARTIALLY_FILLED order across instruments. It returns newly
terminal `OrderStatus` snapshots in submission order. Unfilled orders reject; partial
remainders cancel without changing booked fills, fees, cash, positions or pending
settlement evidence. Repeated sweeps produce no duplicate transitions. Status timestamps
record when expiry was observed, never a retroactive deadline.

`set_simulated_time` delegates to the same sweep. Trusted processing time in `on_tick`
advances expiry before currency, quality, identity or symbol checks. Missing clock or
source timestamps alone cannot advance it. New backward time still fails; a previously
seen old duplicate cannot rewind the clock. A fresh quote after a missed-heartbeat gap
first expires overdue orders and cannot fill them. Per-order acceptance times are retained.

The existing strict **age > TTL** rule is unchanged, using Decimal seconds from integer
microseconds rather than float comparisons. TTL must be finite positive Decimal when set;
explicit `None` still disables it. No numeric production setting changed. Model identity:
`internal-paper-broker-v4`, `expiry_policy=all-orders-on-trusted-time-v1` (ADR-37).

Verification (synthetic/offline):

- `.venv/bin/python -m pytest -q`: **1,536 passed + 115 subtests** on the final tree.
  The first run passed 1,535 tests; final review added the timezone-fallback regression.
- `.venv/bin/python -m pytest -q tests/remediation`: **229 passed**, including **34** new
  F04 regressions. Focused expiry/quote/replay/broker tests: **142 passed**. Coverage includes
  no quotes, other-symbol/rejected/conflicting quotes, partial remainder preservation,
  late fills, exact/submicrosecond TTL values, invalid/disabled TTL, invalid/backward clocks,
  repeated heartbeat, terminal orders, acceptance times, UTC/DST normalization and delivery
  into the existing lifecycle contract without losing pending settlement evidence.
- Import checker: **0 violations**. `mypy domain shared`: **44 files passed**.
  Established three frontend Node files: **43 passed**, no failures/skips.
- New tests pass Ruff lint/format. No introduced Ruff diagnostics in modified tracked
  Python. Global checks remain failing: **1,723 findings (1,592 E501)**; formatting
  **84 files need changes / 329 formatted**. `git diff --check` passes.
  No clean-wheel, Python 3.12, provider/real-session or fresh-process recovery qualification.

**Status: PARTIALLY COMPLETE — Phase 2.** The global expiry component is implemented.
The caller must schedule heartbeat independently of feed traffic and journal/reconcile
terminal statuses. No background timer, governed startup/shutdown or durable broker restore
is implemented here. Retained in-memory status polling is not fresh-process recovery.
Those orchestration, accepted-time persistence, ownership, bounded-state, book-clock and
timing/data-rights gates remain open; no unattended paper session is qualified.

Next experiment: F09, retry an identical idempotency key with each economically relevant
order field changed. Only an identical retry may return the existing order. Stop if a
changed instrument, side, quantity, order type, price or approval can silently return success.
Fee scope (F13) and the governed tick-driven runner remain open.

## 1 December 2026 — Phase 2 execution quote admissibility (F03)

Started from HEAD `6eee891` with earlier work preserved. During this batch, existing
granular commits for the prior work became visible through `57bb533`. The F03 changes
remain uncommitted. The earlier `research/protocol/registry.py` commitment helper is also
still uncommitted and required by the attestation integration; preserve/include it before
treating that commit set as self-contained. Verification below covers the working tree,
not a clean checkout of those commits. No commit/push, provider request, credential or
deployment operation was performed by this batch.

**Reproduced.** The public broker filled a crossed book, and a quote with current receipt
but unknown book time and day-old last-trade time. Both initial boundary regressions failed.
Conversion preserved neither session nor canonical quality findings.

**Implemented.** `QuoteObservation` has optional UTC book time/basis, separate from last
trade, receipt and ingestion. Conversion carries these plus lane/session, canonical quality
findings and source identity, and checks an explicit `ExecutionQuotePolicy` and processing
time. The broker independently rechecks its own policy and processing time. No saved
admissibility boolean grants execution. Missing policy/time/book evidence, unsupported
context/session, invalid chronology, stale receipt/book, excessive book delivery lag and
malformed/crossed/unordered depth cannot fill. Per-instrument/venue book clocks cannot roll
back. Fresh book with old last trade remains usable; LTP fallback on an empty book side
requires its own fresh trade timestamp.

Policy duration/scope/basis inputs have no numeric defaults and are content-hashed. Full
policy/hash is recorded in assumptions; new fills retain processing time, receipt time,
book time/basis and actual broker policy hash. Model version: `internal-paper-broker-v3`;
policy schema: `execution-quote-policy-v1`. Historical artifacts and cost schedules remain
unchanged. Test-only fixture helpers inject explicitly declared processing/book clocks;
mapped-feed positive fixtures now label synthetic enrichment honestly. See ADR-36.

Verification (synthetic/offline):

- `.venv/bin/python -m pytest -q`: **1,502 passed + 115 subtests** in 92.53 s on the final
  tree. The first run passed 1,497 tests; later boundary cases and book-clock checks were
  followed by the final run. Final targeted quote/replay/broker run: **108 passed**.
- `.venv/bin/python -m pytest -q tests/remediation`: **195 passed**, including **54** new
  F03 regressions. Coverage includes missing policy/time/basis, nonregular sessions,
  instrument/venue/lane context, chronology, nonfinite/invalid prices and quantities,
  depth ordering/crossing, old trade versus fresh book, empty-side LTP fallback, delayed
  consumption, stricter broker policy, exact age boundaries, book rollback, retained fill
  evidence and unqualified mapper rejection. Existing replay/expiry/ledger tests are retained.
- Import checker: **0 violations**. `mypy domain shared`: **44 files passed**.
  Established three frontend Node files: **43 passed**, no failures/skips.
- New policy/tests and modified replay tests pass Ruff lint/format. No introduced Ruff
  diagnostics in modified tracked Python versus HEAD. Global baseline still fails:
  **1,723 findings (1,592 E501)**; **84 files need formatting / 328 formatted**.
  `git diff --check` passes. No new clean-wheel, Python 3.12, provider or real-session test.

**Status: PARTIALLY COMPLETE — Phase 2.** The execution gate is implemented. Actual
book-clock semantics, approved thresholds and session/calendar freshness remain unqualified.
The current mapper does not supply a qualified book clock and leaves `None` / `UNKNOWN`;
its raw output therefore cannot execute. Do not manufacture book time from receipt, LTT
or a frame clock, or relabel live/replay data as synthetic to pass the gate. Source/clock
annotations are trusted composition inputs, not independent market proof or governance.
`FeedPipeline.usable()` is not execution authority. Durable/bounded recovery, ownership,
real timestamp authority and other operational prerequisites remain open.

Next experiment: F04, expire every resting remainder from a trusted heartbeat even with
no quotes, invalid quotes or only another instrument's quotes. Preserve booked fills.
Stop qualification if an order remains active beyond its TTL after time advancement or
can fill after expiry. Retry payload conflicts (F09), fee scope (F13) and the governed
tick-driven runner remain open.

## 30 November 2026 — Phase 2 quote replay liquidity (F02)

Starting HEAD: `6eee891`, retaining the uncommitted timestamp and F08 reservation batches.
No prior edits or historical audit/cost artifacts were rewritten. This batch is uncommitted;
no push, provider request, credential operation or deployment was performed.

**Reproduced.** Two deliveries of a quote displaying four eligible ask shares filled four
shares each from one partial order. The per-call shared caps did not survive repeated
`on_tick()` calls. Recapturing an identical feed payload with another receive time and
source reference also created another fill. Fifteen initial regression cases failed.

**Implemented.** The broker records instrument/currency/venue, UTC event time, LTP and
ordered depth as a session-local execution-content identity. Repeated receive/capture
metadata, raw-frame hash, provider labels or provenance cannot replenish that content.
Provider/instrument-scoped nonempty source references and raw-frame hashes bind immutably;
conflicting content is recorded and rejected. Aliases learned from duplicate captures
also become immutable. The feed bridge retains provider, venue and frame hash.

Each observation is spent even if there was no order or latency prevented execution.
Earlier duplicates cannot rewind the clock; later receive time advances it without
execution. Existing matching-instrument expiry still runs on duplicates; a review regression
caught and corrected its initial accidental bypass. A changed book at unchanged last-trade
time remains distinct. Identical content returning after an intervening update is
conservatively suppressed without a qualified independent update identity.

Model identity is now `internal-paper-broker-v2`, with
`tick_replay_policy=quote-content-and-source-once-v1` in its assumptions payload. Costs and
numeric assumptions are unchanged. See ADR-35 and `internal-paper-broker.md`.

Verification (synthetic/offline):

- `.venv/bin/python -m pytest -q`: **1,448 passed + 115 subtests** on the final tree.
- `.venv/bin/python -m pytest -q tests/remediation`: **141 passed**, including **23** new
  replay regressions. Public broker and mapped-feed coverage includes both sides,
  participation caps, old/interleaved repeats, metadata/Decimal/timezone equivalence,
  no-order/latency cases, new orders, source conflicts, multi-instrument frames, provider
  scoping, explicit LTP fallback, clock behavior, expiry and independent ledger checks.
- Import checker: **0 violations**. `mypy domain shared`: **44 files passed**.
  The established three Node test files: **43 passed**, no failures/skips.
- New tests pass Ruff lint/format; no introduced Ruff diagnostics in modified tracked
  Python files versus HEAD. Global baseline remains failing: **1,732 findings (1,601 E501)**;
  formatting **84 files need changes / 326 formatted**. `git diff --check` passes.
  No clean-wheel, Python 3.12, real-session replay or external broker qualification.

**Status: PARTIALLY COMPLETE — Phase 2.** F02's single-instance replay path is fixed.
Seen identities/aliases remain in memory without eviction; durable reconstruction,
bounded session state and single-writer ownership remain open. This is not restart-safe
paper-session qualification. Source identities are consistency evidence, not authenticated
market truth. Unchanged legitimate replenishment may be underfilled, and book-update
semantics/model calibration remain unqualified. Operational Phase 1 timing trust/evidence
also remains open.

Next code experiment: F03, carry quote validity, session and qualified freshness policy
through the execution boundary. Invalid, ineligible-session or stale execution inputs
must produce no fills. Stop paper qualification if conversion loses those restrictions.
Global heartbeat expiry (F04), retry payload conflicts (F09), fee scope (F13) and the
governed tick-driven runner remain open.

## 30 November 2026 — Phase 2 pending-order reservations (F08)

Starting HEAD: `6eee891`, with the completed timestamp batch still uncommitted. This
reservation batch extends that working tree; earlier work and the untracked November 20
audit are preserved. No commit, push, provider call or credential change was made here.

**Reproduced.** A public `PipelineHarness` run accepted 2,376,000 of reference buy notional
against 1,000,000 cash while all orders remained unfilled. Separate risk tests reproduced
pending sells releasing gross/per-position/leverage headroom, and sizing treated their
unfilled proceeds as spendable. Cross-instrument pending buys were missing from cash sizing.

**Implemented.** Held shares plus pending BUY remainders determine BUY exposure. Pending
SELLs encumber sellable shares but free no BUY capacity until fills are booked. Sizing
subtracts the whole-book pending BUY reference notional from booked cash, with no pending
sale proceeds. Invalid pending intents and invalid/locally understated reservation amounts
fail closed. The sequential replay composition recomputes this state before each candidate's
risk/sizing/submission, including earlier orders in the same cycle. Partial fills move their
executed portion into cash/positions; confirmed cancellation/rejection removes the remainder.
The sizing journal records the aggregate used.

Risk and sizing policy markers change their hashes; the replay version is now
`simulation-pipeline-v3`. The old serialization/economics fixture retains its original
bytes. Its test-only identity pins now include the legacy risk/sizing payloads as well as
the legacy runner version. Production paths retain the new identities. No historical
artifact, cost schedule or operator risk threshold was rewritten. See ADR-34.

Verification (synthetic/offline):

- `.venv/bin/python -m pytest -q`: **1,425 passed + 115 subtests** on the final tree.
  The first full run had one legacy identity-pin failure; after the test-only compatibility
  adjustment, its targeted journal/reservation run passed **54 tests**.
- `.venv/bin/python -m pytest -q tests/remediation`: **118 passed**, including **26** new
  reservation regressions: gross/position/leverage, booked-sale release, sellable shares,
  malformed intents/reservations, same-cycle/cross-cycle whole-book cash, differing prices,
  partial fills, confirmed cancellation/rejection and journal evidence.
- Import checker: **0 violations**. `mypy domain shared`: **44 files passed**.
  The three established Node test files: **43 passed**, no failures/skips.
- New test file passes Ruff lint/format. No introduced Ruff diagnostics in any modified
  tracked Python file compared with HEAD. Global checks still fail on the existing baseline:
  **1,732 lint findings (1,601 E501)** and **84 files need formatting / 325 formatted**.
  `git diff --check` passes. No new clean-wheel, Python 3.12 or broker/provider qualification.

**Status: PARTIALLY COMPLETE — Phase 2.** F08's public risk/sizing and sequential replay
paths are fixed and tested. Reservations are current-reference notionals before fees;
market gaps/slippage can still require fill-time rejection. The legacy single-instrument
sizing context may omit the aggregate; multi-instrument callers must supply all pending
buy notional. Low-level broker/lifecycle APIs do not own account-wide reservation state.
Concurrent submission and a newly reconstructed tick-driven session remain unqualified.
No unattended paper, real-capital or subscription release is authorized by these tests.
Operational Phase 1 still needs approved real independent timestamp trust and evidence.

Next code experiment: F02, redeliver the identical quote/book after a partial fill and prove
that executable liquidity cannot be replenished by the replay. Stop paper qualification
if redelivery can create additional fills. F03/F04/F09/F13 and governance/recovery remain open.

## 30 November 2026 — Independent commit-time verification

Starting HEAD: `6eee891`. At the owner's request, OpenCode first committed the holdout
batch as `bd16f61` (store), `0012caa` (guards), `eb147a3` (tests), and `6eee891` (docs).
Verified all four commits in Git. Nothing was pushed; historical `docs/reviews/` stayed
untracked. The timing implementation below is a subsequent working-tree batch.

Implemented offline RFC 3161 receipt verification in `shared/time/attestation.py`.
Domain-separated commitments bind kind, market, subject and SHA-256 content hash. OpenSSL
checks the signed imprint and certificate chain against an operator-supplied, SHA-256-pinned
CA bundle and allowed numeric TSA policy OIDs. Explicit empty CA directory/store and OpenSSL
configuration isolate verification from system trust/configuration. Signed accuracy is
required: `timestamp + accuracy` must be strictly before the eligibility deadline.
Wrong hashes/scope, unknown policy, changed trust, missing accuracy, malformed/oversized
receipts, missing tooling and timeout fail closed.

`TimestampEvidence.attach` verifies before locked, atomic, write-once attachment. Readers
repeat cryptographic verification without repairing files or trusting saved verification
booleans. Trust comes from operator composition, never from receipt metadata. Queries are
generated locally without nonce: the contract proves content existence, not request freshness.
No timestamp authority was contacted by this batch.

Public boundaries now enforce the gate:

- Research evaluation and read-only report reconstruction require the exact experiment
  protocol receipt before both the test window and evaluation start. Without proof,
  real/historical results are non-confirmatory; synthetic results retain engineering
  classification. A forged evidence-pointer flag cannot restore confirmation. Quality
  and integrity failures retain their existing caps.
- Shadow protocols may persist a local snapshot for requesting a receipt, but
  `check_no_drift` and a positive `confirmatory_verdict` require independent timing for
  the exact frozen protocol/configuration. An omitted registry cannot grant eligibility.
- The separate AI comparison requires its frozen-spec receipt before the window/evaluation,
  plus exact primary-arm signal receipts before their decision opportunities. Signal
  commitments include the frozen spec hash. Its holdout writes now supply India lane/window
  metadata rather than creating unresolved global exposure. Other provenance labels cannot
  override missing time evidence.
- Prediction receipts bind exact ledger event hashes, including their preceding chain.
  Corrections require new proof. The reader verifies/exposes one captured text snapshot
  and returns detached nested dictionaries, preventing cached content from changing behind
  an anchored hash.
- Forecast scoring remains descriptive with explicit timing-verification counts. Live-price
  provenance alone cannot grant `LIVE_DATA_SHADOW` without time proof. `evaluate_originals`
  retains a separate audit of original issued forecasts after corrections/invalidations,
  checking their original receipts. Late original commitments remain unscoreable; this does
  not reverse an invalidation or approve the effective forecast.

New artifacts use `validity-report-v3`, `ai-vs-baseline-eval-v2`, and
`ai-vs-baseline-artifact-v2`. Historical artifacts, cost schedules and harness IDs were not
rewritten. Old assertions granting confirmation from local timestamps now expect a cap.
Positive tests use real signed receipts from a generated **local test-only TSA**; these
exercise cryptography and do not establish independence or a qualified track record.

Five public-boundary regressions failed before integration. The expanded timing suite now
has **23 passing tests**, covering signature/trust/hash/policy/accuracy, missing and corrupt evidence,
restart/read-only verification, public report/forecast/spec/signal gates, original forecast
audit, and reader snapshot isolation.

| Command | Final timing-batch result |
|---|---|
| `.venv/bin/python -m pytest -q` | **1,399 passed; 115 subtests passed**, 95.61 seconds |
| `.venv/bin/python -m pytest -q tests/remediation` | **92 passed** (included in the full run) |
| Three configured frontend Node suites | **43 passed**, no failures/skips |
| `.venv/bin/python scripts/check_import_graph.py` | **0 violations** |
| `.venv/bin/python -m mypy domain shared` | **Passed, 44 files**, existing narrow scope |
| New attestation module / test helper / timing tests Ruff check/format | **Passed**, 3 files |
| Modified older Python files vs HEAD lint diagnostics | **No introduced findings** |
| Repository-wide `ruff check .` | **Still fails:** 1,732 findings, including 1,601 E501 |
| Repository-wide `ruff format --check .` | **Still fails:** 84 files need formatting; 324 formatted |
| `git diff --check` | **Passed** |

Runtime: Python 3.14.6, Node 20.20.2, OpenSSL 4.1.0. A first full pass had 1,395 tests;
review then found the separate AI-spec/signal path and a detached-reader requirement.
Those were covered and the final complete run passed above. The documentation retry was
an exact-heading patch mismatch; no code/test failure was hidden by that retry.

**Operational Phase 1 evidence remains open:** no real independent authority is configured
by default and no real prospective receipt has been acquired. Approve trust/policy and test
a receipt for a fresh future-window protocol after reopening before claiming confirmation.
See `research-protocol.md` for the operator workflow.

A receipt establishes a bound on content existence, not public delivery, completeness of
all experiment variants, market-data truth, operator authority or profitability. OpenSSL
checks certificate validity at verification time; online revocation, archival validation,
production trust rotation and publication/completeness policy remain open. POSIX local
locking is not distributed locking. Python 3.12 and clean-wheel qualification remain open.

Next experiment: approve an independent TSA and pin/policy, acquire a prospective receipt,
then reopen and verify the exact hash before evaluation. Stop confirmation on absent, late
or mismatched proof. Next code work: Phase 2 pending-order cash/exposure reservations and
execution integrity. No trading policy, provider credentials, deployment or paid release
was changed by this batch.

## 30 November 2026 — Holdout registry consolidation

Starting HEAD: `a3a1c3b`. The November 24 fixes and existing Slice 13C prototype are
now committed. This batch is applied to the working checkout for review; the November
20 audit artifacts remain untouched historical evidence.

Both `HoldoutRegistry` and `ConfirmatoryHoldoutRegistry` now use
`<evaluation-root>/holdouts/registry.json` (`holdout-store-v1`). One store holds immutable
per-lane declarations, original trial exposure rows, and copies of imported legacy inputs.
All overlap decisions consult both kinds of exposure. The India-only
`ResearchEvaluationService` records its lane and closed test window before invoking the
harness. Changing a dataset hash, protocol, universe or holdout ID cannot make overlapping
exposed dates in that market untouched. This deliberately conservatively treats the whole
market/window as contaminated, including different instrument subsets.

Confirmatory protocol freezes always consult their own root's store. Omitting the old
optional guard does not bypass the check; a guard from another root or market is rejected.
A local POSIX advisory lock serializes import/read/check/write across current-code writers,
and remains held through confirmatory protocol persistence. Atomic replacement preserves
the previous complete snapshot on replacement failure. This is a holdout-specific local
filesystem contract, not a complete session/recovery or distributed locking implementation.

Migration and compatibility:

- Legacy `<root>/holdouts/<id>.jsonl` and `<root>/<lane>/holdouts.json` files are read as
  migration inputs, retained byte-for-byte, and never written by the new adapters. Their
  exposure numbering, status, protocol/run references, original reasons and unknown scope
  are preserved. Repeated migration does not duplicate exposure. New writes go only to
  the canonical file; keep its stable `registry.lock` file with it.
- Old JSONL exposure rows have no lane/window metadata. They remain **unresolved** and
  block every confirmatory window in both markets. Supplying scope on a later row or
  redeclaring the same ID cannot clear that history. Scope recovery requires a separately
  reviewed evidence-backed migration; this batch does not guess scope or provide a reset.
  Exploratory runs may continue under the explicit downgrade policy.
- Conflicting/corrupt histories, removed migrated sources, truncated/reordered trial rows,
  changed boundaries or reset legacy exposure flags fail closed. Monotonic legacy appends
  are imported on the next operation; conflicting old/new writers are rejected. Stop old
  application processes before upgrading: old binaries do not honor the new advisory lock.
  Keep all legacy source files beside the canonical store; do not delete them after import.
- Use the same evaluation root for both APIs. Selecting a different empty root or deleting
  all evidence cannot be detected without an independent checkpoint/anchor. The store does
  not claim protection against an actor rewriting the whole filesystem coherently.
- `ConfirmatoryHoldoutRegistry.path` now points to the canonical file; `data` is a detached
  declaration view, not the complete overlap verdict. Use `overlaps_exposed` for window
  eligibility. `HoldoutRegistry.exposures/status` remain read-only, including when they see
  legacy inputs. The evidence verifier reports an invalid store as unverifiable without
  migrating or repairing it.
- Existing holdout hashes and historical evaluation artifacts are not rewritten. Direct
  legacy `expose` calls without scope remain supported but record unresolved exposure;
  the governed evaluation entry point always supplies scope.

Regression evidence: **16 initial failures and one passing control** before implementation;
the expanded consolidation suite has **21 passing tests**. The related existing/new suites
passed **123 tests and 7 subtests**; all remediation regressions total **69 passing tests**.

| Command | November 30 result |
|---|---|
| `.venv/bin/python -m pytest -q` | **1,375 passed; 115 subtests passed**, 94.54 seconds |
| `.venv/bin/python -m pytest -q tests/remediation` | **69 passed** |
| `.venv/bin/python scripts/check_import_graph.py` | **0 violations** |
| `.venv/bin/python -m mypy domain shared` | **Passed, 43 files** (existing narrow scope) |
| Ruff check/format of `holdout_store.py`, `holdout.py`, consolidation tests | **Passed**, 3 files |
| Modified older modules vs HEAD lint diagnostics | **No introduced findings** |
| Repository-wide `ruff check .` | **Still fails:** 1,743 findings, including 1,611 E501 |
| Repository-wide `ruff format --check .` | **Still fails:** 84 files need formatting; 321 formatted |
| `git diff --check` | **Passed** |

No frontend code changed; the frontend suites were not rerun in this batch. The November 24
43-test result below is historical. Runtime remains Python 3.14.6; CI Python 3.12 and a
clean installed wheel were not tested here. Packaging is still separate open work.

The registry-reconciliation item in Phase 1 is implemented. **Independent protocol/forecast
time evidence remains open**, so Phase 1 and paper readiness remain incomplete. No provider
calls, credential changes, external publication, numeric policy changes or release occurred.

Next experiment: verify an independently timestamped receipt for the exact frozen hash
through the public eligibility path. Missing evidence, a changed hash or a receipt after
the window starts must block confirmation. A local clock or a signed local tag is not a
substitute for independently verifiable publication time.

## 24 November 2026 — First implementation batch (historical record)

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

1. Finish Phase 1: establish independent protocol/forecast time evidence. Registry
   reconciliation is implemented in the November 30 batch above. A locally timestamped signed
   tag alone does not independently prove a pre-window freeze. Preserve existing exposure
   histories during any migration; do not claim confirmation from a new empty registry.
2. Phase 2: pending-order exposure/cash reservations are implemented for the public risk/sizing
   boundaries and replay runner (F08); session-local quote replay protection is implemented
   in the paper broker (F02). Execution quote admissibility is implemented (F03), with
   real clock/session semantics and threshold qualification open. Global heartbeat expiry
   is implemented as a component (F04); independent scheduling/recovery remain open.
   Remaining: conflicting retry payloads and partial
   fill fee scope. The paper broker is not ready for unattended use.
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
