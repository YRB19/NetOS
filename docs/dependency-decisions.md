# Cumulative dependency decisions

Runtime remains standard-library-only. No unrelated dependency upgrades or new
runtime libraries were introduced. The existing development extras are pytest,
ruff and mypy; setuptools remains the existing build backend. Newly introduced
`shared.costs` and `risk_execution.broker.adapters` are explicitly included in
packaging. Development tools were installed into an external staging virtualenv.

The pure Decimal calculator resides in `shared/costs` so research can use it
without importing execution. Domain contracts may import pure shared time and
identifier utilities; Slice 4's standalone ban on all domain→shared imports was
incompatible with every earlier slice and has been narrowed accordingly.

The architecture checker combines all remaining slice restrictions, plus cycle
checks. Both historical script entry points delegate to it. Historical dependency
reports are preserved under `history/slice*/dependency-decisions.md`.

## Slice 4.5A
No dependency added or changed. Runtime stays stdlib-only. pytest was needed only to run 3
fixture-based tests; it was borrowed from the uploaded venv's pure-Python packages via
PYTHONPATH for verification, not added to the project. Renamed
`normalizer.NormalizationResult` -> `AlternateNormalizationResult` (internal only).

## Slice 5
No dependency added or changed; runtime stays stdlib-only (`decimal`, `json`, `bisect`,
`dataclasses`). The research tree is statically checked to import no broker SDK and no
network library (`tests/adversarial/test_research_lookahead.py`). pytest remains unavailable
in this sandbox; new tests are `unittest.TestCase` so they run under both runners.

## Slice 6
No third-party dependency added; runtime stays stdlib-only (`decimal`, `dataclasses`, `bisect`, `calendar`).
Execution path statically checked to import no network library, broker SDK, secret store, `random`, or
wall-clock calls (`tests/adversarial/test_slice6_isolation.py`).

**ADR-9 (architecture decision): new leaf package `simulation/`.** Problem: Slice 6 requires the research
pipeline to run strategy -> risk -> sizing -> broker, but the Slice 5 rule `research -X-> risk_execution`
(Stage 2 §11/§16) must stay: the research environment may never reach execution code. Options: (a) let
`research` import `risk_execution` (rejected — removes the most safety-critical boundary); (b) put the
orchestrator in `risk_execution` (rejected — Plane 3 would depend on research); (c) a separate leaf package
that may import both (chosen). Rules added in `shared/arch_lint/rules.py`: nothing may import `simulation`; it may
not import concrete strategies, LLM, data adapters or governance; `risk_execution` may not import research,
simulation or adapters; risk/sizing/broker may not import each other. Reuses `ResearchHarness` internals
(`_RunState`, `_invoke`, `_validate_candidates`, `_marks`, `_assemble`) by subclassing. Invalidated if a
later slice moves orchestration under a governed deployment boundary.

Additive changes to existing code: `FailureCategory` += `BROKER_REJECTED`, `RECONCILIATION_REQUIRED`,
`SIZING_REFUSED`; `simulation` registered in the checker, graph and `pyproject.toml`.

**ADR-10 (architecture decision, Slice 7): order lifecycle & reconciliation packages, and the `simulation/` audit.**
Problem: order-event handling and multi-ledger reconciliation need a home that cannot manufacture approvals, orders or fills,
and the `simulation/` bridge (ADR-9) had to be re-checked against "research never imports execution". Findings: nothing
imports `simulation`; `research` imports neither `risk_execution` nor `simulation`; ADR-9 stands unchanged. Decision: new
`risk_execution/order_lifecycle` and `risk_execution/reconciliation`, extending (not duplicating) the domain `Order` state machine
and the Slice 6 reconciler; forbidden-import rules added in `shared/arch_lint/rules.py` (lifecycle/reconciliation -> risk engine, sizing,
research, simulation, intelligence, governance, data adapters; risk engine/sizing/broker -> lifecycle/reconciliation; lifecycle ->
reconciliation). No rule was weakened. Open (needs operator approval): `ACKNOWLEDGED -> CANCELLED` contract edge.

**ADR-11 (architecture decision, Slice 7 closure): add `ACKNOWLEDGED -> CANCELLED` to the Order contract.**
Problem: confirmed cancellation of a resting, entirely unfilled order had no legal transition (the Stage 3 §9 diagram only draws a cancel
edge after a partial fill), while Stage 1 FR-3 (Must) and the Stage 3 §10 broker interface require cancellation. Options: (a) keep the
contract and escalate every such cancel to RECONCILIATION_REQUIRED (safe but makes the normal cancel path a halt); (b) add the single
edge for broker-confirmed cancels (chosen); (c) also allow SUBMITTED/APPROVED -> CANCELLED (rejected: no acknowledgement evidence).
Consequences: domain table + simulated broker + lifecycle `_on_cancel` updated; the Slice 6 test that asserted the old behaviour was
superseded (rationale in its docstring); late fills after a confirmed cancel remain quarantined + halted. Invalidated if the operator
rules the diagram authoritative as-is (revert the one edge; every other mechanism is unchanged).

**ADR-12 (architecture decision, Slice 7 closure): explicit atomic file checkpoint for the order lifecycle.**
Problem: snapshot/restore alone did not demonstrate restart safety. Decision: `risk_execution/order_lifecycle/checkpoint.py` — one JSON file,
temp-file + fsync + `os.replace`, mandatory write-ahead checkpoint before any broker call, restore validates version/checksum/request
identity/history, recovery reconciles against retained broker state by client key and never re-sends. No database, queue or third-party
dependency. Limits and unsupported crash windows are listed in docs/order-state-machine-reconciliation.md §12.

**ADR-13 (architecture decision, Slice 7 final closure): idempotent portfolio settlement with its own atomic checkpoint.**
Problem: the crash window between booking a fill in `ResearchPortfolio` and `mark_portfolio_applied` could double-book a fill, and the
portfolio could not be restored. Decision: `ResearchPortfolio.apply_fill` keyed by `fill_id` with a payload fingerprint and an applied-fill
ledger, committed together with the financial state in one checksummed JSON file (`research/harness/portfolio_checkpoint.py`, same
temp-file/fsync/`os.replace` convention as ADR-12, duplicated rather than imported because `research/` must not import `risk_execution/`),
plus `simulation/settlement.apply_pending_fills`. Alternatives rejected: remembering processed fills only in the lifecycle manager (cannot know
whether the portfolio effect was booked); a database or queue (not justified at this scale). One additive `FailureCategory`
(`PORTFOLIO_CHECKPOINT_ERROR`). No new dependency. Limits: docs/order-state-machine-reconciliation.md §12a.

**ADR-14 (architecture decision, Slice 8): durable hash-chained decision journal; additive contract changes only.**
Problem: decisions were only exported at end of run (`decision_records.jsonl`), HOLD/no-trade/skipped outcomes had no canonical
record, and `RiskCheckResult` kept only prose. Options: (a) rival decision model (rejected: Stage 3 §4 names one); (b) add fields to
`DecisionRecord` (rejected: would change every existing artifact byte-for-byte and break reproducibility of old runs); (c) additive
`TerminalState` members + typed journal events carrying the extension data (chosen). Decision: stdlib JSONL journal in
`observability/decision_log/`, per-run stream, sequence + SHA-256 chain, fsync'd append, fail-closed reopen, required (not optional)
in `PipelineHarness`; `RiskCheckResult.evidence`/`evaluable` captured at evaluation time; `FailureCategory.JOURNAL_FAILURE`;
`OrderLifecycleManager.halt_external`. No new dependency, database or service. Consequences: every run needs a journal factory (existing
tests use a test-only in-memory subclass); runs write `journal_ref.json`. Invalidated if multi-process writers are needed (would require a
locking/transactional store) or if the operator rules a new field on `DecisionRecord` preferable (a migration reader is then required).

**ADR-15 (Slice 9): protocol, trial ledger and holdout registry are separate append-only/write-once stores under `research/`.** Problem: free-text pre-registration did not freeze a protocol or count attempts. Chosen: hash-frozen `ExperimentProtocol`, hash-chained trial ledger, holdout identity independent of protocol. Rejected: editing protocols in place; a database. Invalidated by multi-writer needs.
**ADR-16: point-in-time availability is a sidecar provenance contract, not a `MarketData` field.** Avoids changing hashes/old artifacts; `ingestion_time` is never promoted to availability; UNKNOWN is never backfilled. Invalidated if the operator wants the field on `MarketData` (migration reader needed).
**ADR-17: purge/embargo and walk-forward are explicit, documented plans; re-fitting is UNSUPPORTED until a fit contract exists.**
**ADR-18: CSCV/PBO, regimes and quality warnings return typed UNSUPPORTED/INSUFFICIENT_SAMPLE instead of defaults; regime thresholds are required inputs.**
**ADR-19: extended metrics and terminal liquidation are additive; booked costs and hypothetical liquidation are never merged; execution assumptions are disclosed (UNMODELLED/ASSUMED_UNVERIFIED).** No new dependency.

**ADR-20 (Slice 9 closure): one enforcing evaluation service + verifiable evidence + write-ahead trial lifecycle + report schema v2.** Problem: registries were independent helpers and `build_report` trusted caller-supplied strings. Chosen: service orchestrates existing modules; evidence is re-verified from stores; ledger gains optional START/TERMINAL lifecycle fields (only present on new lines, legacy hashes unchanged) and `TrialOutcome.STARTED`; report v2 separates validity from criterion outcome. Rejected: database, locking layer, changing harness logic. Invalidated by multi-process writers (needs locking). No new dependency.

**ADR-21 (Slice 10): Operator Console = stdlib read-only HTTP API (`console_api/`) + dependency-free ES-module frontend (`frontend/`), loopback-only.** Problem: no UI stack existed. Options: (a) React + TypeScript + Vite (preferred by the brief) - **not buildable here: the sandbox has no network, so neither packages nor a verified build were possible**; (b) FastAPI/Flask backend - rejected, a new dependency for a handful of GET routes; (c) server-rendered HTML - rejected, mixes presentation with data access and hinders a stable API; (d) stdlib `http.server` JSON API + vanilla ES modules with pure view functions (chosen; zero dependencies, no build, CSP-strict, testable with `node:test`). Decision: GET-only API reusing `JournalReader`/`read_journal_file`; static frontend served same-origin; bind refused for non-loopback hosts; `console_api` is an import-graph leaf forbidden from execution, strategy, risk, sizing, broker, simulation, governance, data, research and journal-write modules (checked in both architecture checkers and by a `sys.modules` test). No new Python or npm dependency. Trade-offs: no typed frontend, no component library, hand-rolled routing. Invalidated if the operator mandates React/TS (the API and view-model contract are framework-neutral; only `frontend/` would be replaced) or if the console must become network-accessible (needs a separate approved authn/authz/hardening change and a production-grade server).


**ADR-22 (Slice 11): network-capable model providers live only in the leaf package `model_providers/`.** Problem: the Anthropic adapter must open HTTPS, but a Slice 6 test (kept) forbids network modules in `intelligence/`. Options: (a) relax that test; (b) put the adapter in `data/adapters`; (c) new leaf package. Decision (c): no plane may import `model_providers`; it may import only `intelligence.llm_component.{provider,prompt}` types and holds no broker/risk/governance/data/research access; composition happens in an explicit script. Enforced by new import rules and `tests/adversarial/test_slice11_boundaries.py`. Invalidated if a verified need arises for provider calls inside a plane.

**ADR-23 (Slice 11): disclosure context is paired with a FeatureSnapshot by reference; `FeatureSnapshot` is unchanged.** Changing it would alter identity of every stored snapshot/fixture. `DisclosureContext.input_snapshot_id` + `context_hash` are journaled; old snapshots remain valid (tested).

**Dependencies (Slice 11): none added.** Anthropic access uses the standard library (`urllib`); no SDK, LangChain/LangGraph or orchestration framework. Env: `ANTHROPIC_API_KEY`, `ANTHROPIC_MODEL`. No database or frontend framework added.


**Slice 11 provider addition (no new ADR; within ADR-22):** `model_providers/nvidia_provider.py` and `factory.py` live in the same leaf package under the same import rules. NVIDIA hosted Chat Completions via the standard library; env `NVIDIA_API_KEY`, `NVIDIA_MODEL` (default candidate `moonshotai/kimi-k2-instruct`), `NVIDIA_BASE_URL` (default `https://integrate.api.nvidia.com/v1`, https only). Provider choice is explicit; there is no fallback to another provider. No dependency added. Endpoint/model ids are operator-supplied and unverified by this build.

**ADR-24 (Slice 12): evaluation analysis in `research/ai_eval/`, orchestration in `tools/`, record/replay in `model_providers/replay.py`.** Problem: the comparison needs the research analysis layer and the full pipeline (risk, sizing, simulated broker), but `research` may not import execution and nothing may import `simulation`. Options: (a) let research import the pipeline; (b) put the evaluation in `simulation/`; (c) pure analysis in `research/`, composition in an explicit script outside the planes. Decision (c), mirroring ADR-22. Replay of recorded provider responses lives in the leaf `model_providers/` (no network code; imports only `intelligence.llm_component.{provider,prompt}` types plus the hashing utility). No dependency added. Consequence recorded, not decided: `confidence` is not consumed by sizing/risk, so AI arms are path-identical to Tier-2; letting it matter is a governed contract change for a later ADR. Invalidated if a plane needs to run the comparison itself.



## Slice 13 ADRs (2026-11-11)

### ADR-25 — Market lanes are independent; US internal execution stays BLOCKED
**Problem:** two markets must run as separate experiments, but `shared.costs.CostEstimate` and the simulated broker are India-shaped (STT/SEBI/GST/stamp duty).
**Options:** (a) reuse the India estimate for US with relabelled fields; (b) build a US-only executor; (c) block US internal execution until a jurisdiction-neutral cost breakdown exists.
**Decision:** (c). `markets/` holds lane specs, readiness gating and a standalone, unverified US cost model that is wired to nothing. (a) would mislabel costs; (b) is a competing execution implementation, which the brief forbids.
**Consequence:** US internal sessions report `BLOCKED` and raise `InternalPathBlocked` before any broker call. **Invalidated by:** a jurisdiction-neutral cost interface (follow-up slice).

### ADR-26 — Neutral read-only `prediction_ledger/` leaf; writer in `observability`
**Problem:** the evaluator (in `research`) must read the ledger, but an existing guard forbids `research` importing `observability`.
**Decision:** record models + verifying reader live in a neutral leaf package; the append-only writer stays in `observability/prediction_ledger/ledger.py`. Existing guard not weakened. Same split for observations (`data/live/reader.py` vs `store.py`).

### ADR-27 — External paper is a contained comparator
Frozen `ApprovedIntent`; deterministic platform-scoped client order id; unknown results resolved by read-back before any retry; all adapter exceptions contained in the mirror; separate ledger. Only a mock ships; real platform status stays `NOT CONFIGURED` until verified.

### ADR-28 — Readiness requires cited primary sources
A lane/branch is `OPERATIONAL`/`AVAILABLE` only if every required check is `VERIFIED` with a primary-source reference and access date. Shipped defaults verify nothing, so nothing is operational.


## ADR-29 — Provider-neutral market-data feed layer; transports as a leaf package (Slice 13B, 2026-11-13)
**Context.** 13A left Upstox as a provisional candidate with after-hours evidence only. 13B needs a feed layer that survives a provider
change and cannot give strategy, risk, research or execution code any path to a socket, a credential or a provider schema.
**Decision.** (1) `data.live.quote.QuoteObservation` is the canonical tick/quote record (no provider vocabulary; event / available /
ingestion times separate; UTC). (2) `data.live.feed_contract` holds the provider-neutral contracts (frames, transport events, bounded
`ReconnectPolicy`, fail-closed `FeedSupervisor`); the supervisor has no default thresholds. (3) `data.live.upstox_v3` is the pure
decoder + mapper (injected clock, no network); provider fields stop there. (4) `feed_transports/` is a new LEAF package (same pattern
as ADR-22 `model_providers`): the only place that opens HTTP/WebSocket connections or reads tokens; no plane may import it, it may import
only `data.live` contracts, `markets`, `shared`. Composition lives in `tools/`. (5) Raw bytes are captured (hash-chained) BEFORE mapping;
replay must reproduce identical observations. (6) Existing `QualityEngine`/`ObservationStore` are reused via `candle_to_live_observation`
and `to_quality_feed_event`; nothing in the bar pipeline changed.
**Consequences.** Import-graph rules added (`feed_transports` leaf; `data.live.upstox_v3` unreachable from intelligence, risk_execution,
research, observability, simulation, governance, console_api, domain, markets, prediction_ledger, model_providers). A second provider is a new
mapper + transport; nothing downstream changes. A capture file contains provider market data and is git-ignored.
**Not decided.** Staleness/silence thresholds and reconnect budget (must come from an active-session capture); the I1/1d candle timestamp
semantics; the `ltt` epoch unit (assumed ms, configurable, flagged on every quote); provider approval (13A rights gate still open).


## ADR-30 — Jurisdiction-neutral cost breakdown and Indian internal paper broker (Slice 13C, 2026-11-13)
**Decision.** (1) Costs are exposed through `NeutralCostBreakdown` (named components) wrapping, never replacing, the India calculator; V1/V2 outputs are
frozen by golden tests. (2) `markets.cost_registry.neutral_cost_model` is the sole lane->cost lookup and enforces jurisdiction/currency. (3) The Indian
internal paper broker extends the existing simulated broker's lifecycle and swaps only the fill engine for a tick/depth model with explicit, versioned,
required assumptions. (4) The broker consumes `MarketTick` defined inside `risk_execution`; `simulation.multi_market.paper_feed` converts 13B quotes; new rule
`risk_execution -X-> data.live, feed_transports`. (5) No external call of any kind. **Not decided:** calibration of latency/slippage/participation; TR-5
trade type; US internal broker and verified US schedule (13F); readiness flags for lane status are NOT flipped by this ADR (India data source still unverified).

## ADR-31 — Evidence-integrity remediation contracts (2026-11-24)

Both research/execution harnesses share replay selection and availability-aware data
identity. Bar-clock cycles require some contemporaneously available observation; delayed
publications are never backdated. Version new runs as `research-harness-v2` and
`simulation-pipeline-v2`; preserve historical artifacts and cost schedules.

The per-market holdout registry has immutable closed interval boundaries, idempotent
declarations, monotonic exposure and atomic snapshots. Closed boundaries match evaluation
windows. Reload before updates to avoid overwrites by sequential stale handles. This is
still a single-writer contract; it does not consolidate the older trial registry yet.

Prediction writer and read-only verifier share semantic event validation. Forecast identity,
target/window, benchmark, configuration, status and evidence designation cannot change
under a correction. Event times must be UTC and nondecreasing; inputs/creation precede
commit. Snapshot nested dictionaries before persisting/retaining state. Invalid historical
entries fail verification without rewriting them. Actual publication time still requires
independent evidence; caller timestamps and hash chains do not supply it.

Transport liveness and quote readiness are separate contracts. `FeedPipeline.usable`
requires an explicit quality policy and fresh valid regular-session quotes for every
required instrument after reconnect. It does not establish executable-book age, equate
last-trade time to book time, or finalize candles. Late revisions remain captured but
cannot become usable or refresh freshness by bypassing the delivery-lag rule.

No dependency was added and no Python/line-length policy was changed. These fixes do not
approve any market lane, session, risk setting, AI economic influence or paid release.

## ADR-32 — One holdout exposure store across research APIs (2026-11-30)

**Problem.** Trial evaluation exposures and per-market holdout declarations had independent
files and checks. A protocol freeze could omit its optional guard; changing dataset/holdout
identity could also evade an exact-ID trial reuse check.

**Decision.** Keep both public adapters over `research.trials.holdout_store.HoldoutStore`,
with one `holdouts/registry.json` per evaluation root. Closed interval overlap in the same
market establishes reuse, irrespective of dataset/universe/holdout identity. Scoped rows
cannot later change their lane or boundaries. The India-only evaluation service records
scope before running; per-market confirmatory freezes always use the same-root store and
hold its lock until their protocol file is persisted. REJECT refuses exposed windows;
the explicit downgrade policy retains subsequent exposure as non-confirmatory.

Import both legacy formats monotonically and retain their source bytes. Unknown legacy
scope contaminates both markets until independently evidenced scope recovery; new metadata
cannot overwrite it. Corruption/conflict/truncation/reset or missing migrated sources fails
closed. Keep legacy files and the stable lock file; upgrade all writers together. Read-only
trial/evidence access merges legacy inputs in memory without persisting migration.

**Tradeoff.** Market/window contamination is conservative across instrument subsets. The
snapshot retains all exposure history and migration inputs, so storage/scan cost grows with
history. POSIX `fcntl.flock` provides cooperative local filesystem serialization on the
current macOS/Linux targets; network filesystems, Windows and mixed old/new writers are not
qualified. No dependency or historical ID/cost schedule changed. Atomic storage and locking
do not independently attest time or prevent coherent deletion/rewrite of all evidence.

**Verification.** Cross-API/public evaluation and freeze tests, lane isolation, closed-end
overlap, immutable scope, legacy import/reopen, corrupt/reset/truncated evidence, replacement
failure, read-only verification, competing processes and freeze/write serialization. See
`remediation-progress.md` for exact commands and results. This supersedes ADR-31's temporary
single-writer/two-registry limitation; broader session governance and independent timing
remain open.

## ADR-33 — Independent commit-time bounds; no authority by default (2026-11-30)

**Problem.** Local protocol, AI-spec and forecast timestamps can be caller-supplied or
backdated. Hashes establish identity, not independently when content existed.

**Decision.** Offline RFC 3161 verification with domain-separated commitments, an explicitly
supplied pinned CA bundle and allowed numeric TSA policy OIDs. OpenSSL verifies signatures,
imprints and chains using isolated trust paths/configuration. Parse its UTC/accuracy output
only after successful cryptographic verification. Require signed accuracy and
`genTime + accuracy < deadline`; missing accuracy is not perfect precision. The receipt
cannot choose trust or assert that it is verified.

No Python dependency or numerical trading policy changed. A capable OpenSSL CLI is an
explicit runtime capability, tested with OpenSSL 4.1.0 on macOS. Missing tooling/trust caps
eligibility. Receipt attachment uses atomic replacement and local POSIX advisory locking;
verification is read-only. Queries are offline and omit nonce because they prove content
existence, not freshness of a particular request. No authority is contacted automatically.

Research confirmation requires the protocol receipt before window/evaluation start. Shadow
confirmation requires the exact frozen configuration. AI comparison requires the separate
spec receipt and exact primary-arm signal receipts before their decision opportunities.
Forecast receipts bind ledger event hashes; corrections cannot inherit original proof.
Keep original forecast scoring separately auditable after later amendments/invalidation.

New schema versions record these contracts without rewriting historical artifacts. Tests
use generated local test-only TSA keys and actual OpenSSL verification; they do not establish
independence. Production trust approval, prospective receipts, publication/completeness,
online revocation and long-term validation remain open. Time evidence is not profitability,
operator authorization or subscription qualification.

Sources reviewed 2026-11-30: [RFC 3161 §2.4.2](https://www.rfc-editor.org/rfc/rfc3161.html),
[OpenSSL timestamp query/verification](https://docs.openssl.org/4.1/man1/openssl-ts/).
See `remediation-progress.md` and `research-protocol.md` for verification and operation.

## ADR-34 — Independent pending-order reservations (2026-11-30)

**Problem.** Unfilled sells reduced projected exposure and funded replacement buys.
The replay composition also omitted cash reserved by buys in other instruments. A
synthetic public-runner regression submitted 2,376,000 of reference buy notional against
1,000,000 cash while all orders remained unfilled.

**Decision.** Long-only BUY exposure is held quantity plus all pending BUY remainders,
without netting pending sells. SELL capacity is held quantity less pending sells;
unfilled buys are not sellable. Sizing subtracts whole-book pending BUY reference
notional from booked cash and never adds pending sell proceeds. Invalid pending
sides/quantities or invalid/locally understated cash reservations fail closed.

The existing sequential replay runner supplies all live remaining orders immediately
before each risk/sizing/submission sequence. Settlement books executed fills first;
only the unfilled remainder stays reserved. Confirmed terminal remainders are removed.
Sizing journal evidence includes the aggregate. A single-instrument sizing caller may
retain the legacy `None` aggregate fallback; multi-instrument callers must supply it.

`exposure_policy=held-plus-pending-buys-v1` enters the risk configuration hash;
`reservation_policy=pending-buys-only-whole-book-v1` enters sizing identity. The replay
version is `simulation-pipeline-v3`. Historical artifacts/cost schedules stay unchanged.
No dependency, production threshold or dependent execution policy is introduced.

**Limits.** These are current-reference reservations before fees, with no guaranteed
fill-price bound. Low-level broker/lifecycle calls do not own an account-wide price,
portfolio or reservation authority. Concurrent submission, fresh-process recovery,
governed tick-driven composition and remaining Phase 2 defects still require work.
Synthetic tests establish the exercised contracts, not an unattended paper session.

## ADR-35 — Process paper quote liquidity once across delivery (2026-11-30)

**Problem.** `InternalPaperBroker.on_tick()` recreated depth participation caps on each
call. An identical quote refilled a partial order, including after recapture with a new
receive timestamp or source reference. Sharing liquidity within one call did not prevent
replenishment across calls.

**Decision.** Session-local execution-content identity is instrument/currency/venue,
UTC event instant, LTP and ordered depth. Decimal equality handles equivalent numeric
scales. Receive/capture metadata and provenance cannot refresh that identity. Preserve
provider, venue and raw-frame hash at composition; bind nonempty source references and
frame hashes immutably by provider/instrument. Reject conflicting content, including
rebindings of aliases learned from duplicate captures. Keep identities even when no order
fills or latency prevents execution. Record duplicate counts; emit no duplicate fill.

Last-trade time is not treated as a book sequence: changed depth at the same trade time
can be distinct. An unchanged earlier execution payload is conservatively suppressed
after intervening updates. Provider update semantics/calibration remain unqualified.
Duplicate receive time may advance the monotonic simulation clock and perform existing
matching-instrument expiry checks; it cannot supply liquidity. Previously seen older
duplicates do not rewind time, while new out-of-order input retains the clock rejection.

`internal-paper-broker-v2` and `tick_replay_policy=quote-content-and-source-once-v1`
identify the changed model. No dependency, numeric trading assumption or historical cost
schedule changed. Public broker and mapped-feed regressions cover both sides, shared caps,
metadata changes, conflicts, late/old repeats, empty references, latency and expiry.

**Limits.** Identities are caller-supplied consistency evidence, not market authentication.
Seen content/aliases are retained without eviction in memory; durable recovery, state
capacity and ownership are Phase 3 work. Quote validation/freshness, global heartbeat TTL
and fee-scope defects remain separate gates. No unattended session qualification follows.

## ADR-36 — Explicit quote admissibility at conversion and execution (2026-12-01)

**Problem.** Canonical quote conversion dropped session and validity information; the
broker accepted crossed depth and a current receipt with unknown book age. Last-trade
time cannot substitute for independently qualified book-update semantics.

**Decision.** Add optional canonical book time/basis, left unknown by the current mapper.
Carry these plus lane, session, ingestion time, quality findings and source identity into
the broker-facing tick. A frozen `ExecutionQuotePolicy` provides explicit instrument/venue
scope, allowed clock bases, receive/book ages, book delivery lag and separate LTP age.
There are no numeric defaults or new runtime dependencies. Only regular sessions are
modelled. Missing policy, processing time or book-clock evidence fails closed.

Conversion checks canonical validity and the supplied policy; the broker recomputes
admissibility against its own policy and processing time. Reject malformed/crossed/unordered
depth, invalid context/timestamps, stale input and per-instrument/venue book-clock rollback.
Fresh book with old trade remains usable; fallback on an empty book side requires fresh
LTP. Synthetic clock declarations cannot qualify live/replay observations. Rejections
produce no financial effects; conflicting/replayed content retains ADR-35 protections.

Use `internal-paper-broker-v3` and `execution-quote-policy-v1`. Full policy/hash enters the
assumptions payload; each new fill records processing, receipt and book time/basis plus
broker policy hash. No historical artifact, cost schedule or numeric trading policy is
rewritten. Fixtures inject declared synthetic clocks explicitly, including mapped-feed
examples formerly using unqualified replay metadata.

**Limits.** Clock/session labels and injected processing time remain trusted composition
inputs, not cryptographic market evidence or implemented governance. The raw mapper has
no qualified book clock and is blocked until that external contract is established.
Threshold calibration, session/calendar freshness, heartbeat expiry, bounded/durable
recovery and single-writer ownership remain open. This gate is not paper-session approval.

## ADR-37 — Global expiry on trusted paper time advancement (2026-12-01)

**Problem.** Expiry lived in the validated matching-symbol quote loop. No quotes,
other-symbol traffic or rejected quotes left overdue orders active. Manual clock
advancement also did not expire them.

**Decision.** `heartbeat(now)` normalizes trusted time to UTC and sweeps every active
order. Return newly terminal `OrderStatus` snapshots for existing lifecycle processing;
unfilled orders reject, partial remainders cancel, all booked financial effects remain.
`set_simulated_time` uses the same path. Valid processing time passed to `on_tick` advances
expiry before any quote checks; provider timestamps cannot advance the clock alone.
Previously seen older duplicates cannot rewind it, and new backward time remains an error.

Preserve strict `age > TTL`, comparing Decimal seconds from integer microseconds with the
finite positive Decimal TTL. Explicit `None` still disables expiry. No numeric production
threshold or dependency is introduced. Record actual observation time, not a retroactive
deadline transition. Repeated sweeps are idempotent; a late quote cannot fill an already
expired order. Model identity is `internal-paper-broker-v4` with
`expiry_policy=all-orders-on-trusted-time-v1`; historical cost/artifact records are preserved.

**Limits.** This deterministic component has no ambient wall clock or background timer.
The future governed runner must schedule independent heartbeats, persist/reconcile terminal
evidence and enforce startup/shutdown and fresh-process recovery with original accepted
times. Retained in-memory statuses do not prove durable recovery. Those orchestration,
ownership and state-capacity gates remain open.
UTC normalization prevents timezone fallback from rewinding elapsed order age.

## ADR-38 — Bind order keys to immutable intent at both submission boundaries (2026-12-01)

**Problem.** Broker and lifecycle duplicate branches silently returned an existing order
for a changed request with the same idempotency key. A 10-share request followed by a
20-share request appeared successful as a duplicate of the 10-share order at both boundaries.

**Decision.** Compare the complete frozen `OrderRequest` to the retained original before
any duplicate success. This covers instrument, side, quantity, order type, optional price
and approval identity, preserves numeric equality, and avoids a lossy second fingerprint.
A changed request raises typed `IdempotencyConflict`, a `BrokerRequestError` subtype.
Broker conflicts increment a distinct diagnostic counter; do not change sequence, order,
fills, ledger or duplicate count. Known keys are checked before test faults for new placements.
Equal retries return the current original status even after rejection, cancellation, fills
or a lost response; they neither consume faults nor replenish anything.

Lifecycle local conflicts record/persist a halt and audit row before raising, without
resending or changing original financial/order state. Exact local duplicates revalidate
the supplied approval. If the broker instead holds foreign intent, persist the distinct
`IDEMPOTENCY_CONFLICT` submission status, halt, keep the broker ID unbound and quarantine
key-only events. Uncertain-submission lookup and restart replay cannot adopt that order.
No automated conflict resolution is introduced. Restore also checks the actual request key
against its snapshot, not just the caller's dictionary lookup key.

Version the execution contracts as `simulated-broker-v2`, `internal-paper-broker-v5` and
`order-lifecycle-snapshot-v3` (reads V1/V2). Keep historical artifacts and costs unchanged;
the frozen Slice 7 serialization test explicitly pins its historical broker identity.
No dependency or numeric production policy changes.

**Limits.** The broker key namespace is its single instance/account ledger, not a global
multi-account service. Bindings/counters remain in memory; lifecycle checkpoint persistence
does not reconstruct broker, portfolio or feed state. Durable single-writer recovery and
independent orchestration remain open. This is a synthetic contract check, not session
qualification or evidence of profitability, broker compatibility or paid-product readiness.
## ADR-39 — Incremental cumulative-order cost booking (F13, 1 December 2026)

**Trigger.** A 10,000-share intraday order at 100 booked 40 of brokerage when
filled in two halves, although its pinned schedule caps one order at 20.
An explicit synthetic delivery-flat schedule reproduced the same reset in the bar broker.

**Decision.** `india-order-cumulative-components-v1` is a simulation booking policy
shared by both brokers. Sum actual executed turnover for each accepted order; evaluate
the pinned India calculator on that exact sum, rounding each cumulative component to
paisa with its existing HALF_UP rule. Book only the component differences since the
last successful fill. Brokerage, STT, exchange charges, SEBI charges, GST and stamp
duty all use this declared **order** scope. In particular, GST accrues on cumulative
rounded brokerage/exchange/SEBI charges; it is not recalculated on each isolated fill's
brokerage cap. The calculator depends on turnover, side and trade type, so use exact
turnover rather than an approximate cumulative average price. No schedule/rate changes.

Only a successful fill commits the cumulative fee state. Unfilled quantities, rejected
fills, cancellation, expiry, duplicate quotes and exact retries add no fees. Each order
has its own accumulator; a new key begins a new order and a new cap. The fill report
contains the incremental `CostEstimate`; paper records contain matching neutral components.
Both views are cross-checked before booking. Portfolio settlement continues to book the
reported increment once. This fixes the fee contract independently of ledger equality.

**Identity and compatibility.** Bar broker V3 and paper broker V6 supersede V2/V5.
The policy is in bar config identity, paper assumptions, new fill charge notes and paper
fill records, together with cumulative executed turnover/cost in the notes. A missing
paper-record policy defaults to unknown, not evidence of this policy. Historical V1/V2
calculator outputs, schedules and serialized fixtures remain unchanged. The compatibility
test explicitly pins legacy identities and per-fill booking in test-only hooks.

**Limits.** Aggregation/rounding scope is an explicit simulation convention, not a
verified broker contract-note rule. Per-fill, per-day, per-security and delivery-debit
charges are not supported by this policy; neither are fee corrections/rebates. New
multi-fill results may differ from historical per-fill rounding and need their new model
identity. The existing paper trade-type choice/default is unchanged; production trade
style, broker schedule and contract-note rounding still require qualification. The fee
accumulator is instance-local, like the broker orders/fills. Durable broker restoration,
ownership, independent scheduling and governed sessions remain open.
