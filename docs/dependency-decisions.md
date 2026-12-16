# Cumulative dependency decisions

## ADR-73 — Explicit governed daily-loss stop

**14 December 2026.** Bind the owner's selected INR 200 daily-loss limit as an opt-in
captured ORB execution policy. Anchor the single intraday session to signed initial cash;
include booked fees and an adverse bid mark less a standalone hypothetical exit fee.
Latch at the threshold, cancel pending entries and reuse ordinary risk/sizing-derived
later-book exits. Persist the observation in existing risk memory rather than creating
another journal, broker or approval mechanism. Reconstruct it from original broker/feed
prefixes, reject changed/missing/reset observations and retain truthful nonflat outcomes.
Legacy unconfigured policies gain no daily-stop claim. New source/limit bindings require
new operator-owned artifacts; no old grants or evidence are migrated. See the
[contract and acceptance cases](daily-loss-stop.md). Actual feed/operator and hosted
qualification remain separate; this code grants no execution authority.

## ADR-72 — Frontend coverage and hosted CI handoff

**12 December 2026.** Fix the explicit npm file list that silently omits the four
market-observation tests (43 tests instead of 47). Select `tests/*.test.mjs` and run the
same npm command in an independent Node 24 CI job. Keep this zero-dependency frontend
without an install/build step or dependency cache; use read-only repository permission,
no persisted checkout credentials and the verified setup-node v7 commit. Node 24 is an
LTS release per [the official release schedule](https://nodejs.org/en/about/previous-releases);
[action inputs](https://github.com/actions/setup-node) are checked against its current README.
Do not infer hosted success from local checks or from the old main-branch distribution run.

The existing repository is public. Preserve the dirty ADR-67–71 checkout and index, prepare
an isolated local branch with the reviewed cumulative source delta, and require explicit
owner authorization before publishing that unpublished code there. No push, PR or merge
has occurred. Existing credential files, raw captures and original artifact/report trees
must not enter the handoff. No application Python or financial/authority policy changes.
See [dated evidence and stop criteria](qualification/2026-12-12-hosted-ci/README.md).

## ADR-71 — Clean root lint/format baseline

**12 December 2026.** Clear the configured root Ruff baseline while retaining its existing
100-column/Python 3.12 policy and E/F/I/UP/B rules. The audit’s proposed 120 columns is an
option, not an approved requirement; the current policy can pass without weakening it.
Use mechanical formatting/import fixes and AST-checked source wrapping. Preserve literal
values and original unused imported bindings; remove formatting-only skip markers. Review
all other findings separately: explicit truncating zips, immediate closure time capture,
dead ICICI URI guard, test local/helper/default names and exact exception assertions.
No new exclusions, error suppressions, risk settings, policy versions or operator authority.

All 172 changed Python files match the documented normalized AST comparison, including
literal values. Import ordering/reflection/runtime behavior still require actual tests.
Independent probe Python files remain in Ruff’s existing scope and its offline tests remain
separate from NetOS; packages still exclude the probe. The existing blocking CI steps now
have a locally clean baseline; do not infer a hosted run. New source hashes need new
approved bindings and original artifacts remain immutable. See [contract](lint-baseline.md)
and dated qualification. No actual paper session or economic qualification.

## ADR-70 — Wider blocking paper-core typing

**12 December 2026.** Replace advisory typing with an independent blocking CI matrix
for CPython 3.12–3.14, using the existing hashed development tools. `mypy-paper.ini`
selects domain, shared, markets, risk_execution and governance: 91 files. Check unannotated
function bodies, report missing imports, retain unused-ignore detection. Invoke
`python -m mypy --config-file mypy-paper.ini`; do not depend on the inherited lint job.

Initial analysis reports 54 errors across ten files. Add explicit state/container types,
private TypedDicts for the existing journal envelopes, correct broker-status annotations,
local variable names and precise casts only after existing runtime guards/postconditions.
Remove two obsolete ignores; add no new ignores or disabled error codes. The source-module
fingerprint guard explicitly handles a missing module already rejected by its path check.
Runtime approval, ownership, fill, quote and JSON validation stay authoritative. Schemas,
thresholds, policy versions and financial arithmetic remain unchanged. Annotating a lease
subclass reflects its existing mandatory owner check; it does not grant a lease.

Six actual-checker tests copy application source and exercise the checked configuration:
clean scope passes; a string order quantity inside an unannotated function fails in each
selected package. Static typing remains gradual: unannotated signatures and validated JSON
boundaries still contain Any; casts are not runtime validation. Full-repository strict
coverage is not claimed. Local evidence is separate from hosted CI and operating evidence.
New source hashes require newly approved bound artifacts; never rewrite retained ones.
See [the typing contract](paper-core-typing.md). No actual paper activation.

## ADR-69 — One architecture command and checked scan scope

**12 December 2026.** Remove the two legacy script entry points and centralize rule/cycle
composition in `shared.arch_lint.api.check_import_graph`. All active consumers use that
API or `python -m shared.arch_lint.cli [ROOT]`. The three preceding commands already share
engines and are proven equivalent on clean, forbidden and cyclic fixtures before removal.
Rule definitions remain byte-identical; the graph changes its usage docstring only.
Installed probes expose absolute-parent exclusions incorrectly hiding source under `build`;
make rule-scan exclusions relative to the requested root and require eligible plane source.

Fix their shared false-clean behavior: a missing root previously passes. Require an existing
directory containing recognized plane source; reject empty/unrecognized scopes, unreadable
or unparsable source and extra CLI arguments with exit 2. Violations/cycles remain exit 1;
valid clean scope remains exit 0. Add regressions before implementation and keep boundary
poisons intact. An independent dependency-free CI job runs this single command and existing
unittest poisons. Static analysis is not runtime isolation or complete dependency inference.
Preserve retained artifacts/qualifications and financial policy; changed component sources
need new bound operator artifacts. See [commands and limits](architecture-checker.md).

## ADR-68 — Offline source/history/export secret gate

**12 December 2026.** Add a separate mechanical security gate with Gitleaks 8.30.1,
checksum-pinned official Mac arm64/Linux x64 archives and executables. Acquisition is an
explicit command; scanning is offline and refuses unverifiable binaries, shallow history,
changed inputs, unsafe export members and scanner/report errors. Scan nonignored working
source, all reachable Git patches and supplied exports. Independent security CI proves
canaries; distribution CI scans each built wheel/sdist. No runtime dependency change.

Default rules remain enabled, with provider-assignment/authenticated-URL rules and narrow
path-plus-line exceptions for reviewed SHA digests, console order IDs and two literal fake
key fixtures. No baseline, blanket test/docs suppression or inline ignore. Emit only
redacted metadata and hashes; preserve ignored credentials, captures and old qualifications.
A pattern scan is not credential rotation or provider/operator qualification. Historical
probe exposure remains an owner rotation/revocation task. See [scope and commands](secret-hygiene.md).

## ADR-67 — Bounded Python support, hashed dependencies and portable journal writing

**11–12 December 2026.** Close the independent mechanical reproducibility item while actual
feed semantics/permission and approved operator setup remain unresolved. Declare CPython
3.12–3.14, default 3.14, and align Ruff/mypy to the minimum. Pin the existing runtime/dev
versions and preceding build backend/tools. Preserve frontend and financial policy bytes.
The min/max suite exposes an existing
3.12 atomic-JSON memory regression: 26.5 MB transient use exceeds the retained 8 MiB limit.
Stream encoder chunks into the same temporary-file/fsync/replace path; prove identical
sorted/indent-1 bytes and failure cleanup without raising that limit. Record universal
SHA-256 pip locks for runtime, dev and build profiles;
use uv 0.11.25 only for explicit regeneration, preserving existing pins unless an update
is requested. A stdlib offline guard binds inputs/locks and refuses stale, unhashed or
inconsistent versions. Hashes do not establish package safety or market-data permission.

Install third-party wheels with required hashes in fresh environments, then install the
local first-party project without dependency resolution or build isolation. Build from
sdist with the locked backend, check exact installed runtime closure and Python metadata,
and retain min/max tests. Independent CI matrices cover 3.12/3.13/3.14 despite inherited
lint debt; hosted execution is separate evidence. Interpreter patches, pip bootstrap,
compiler binary/registry/OS trust and bit-identical builds remain outside package locking.
See [setup](../requirements/README.md) and the dated evidence. No actual paper session,
operator provisioning, default financial changes or promotion is authorized.

## ADR-66 — Evidence discovery and supervised ORB rehearsal without implicit approval

**11 December 2026.** The owner requests qualified feed/operator rehearsal but does not
know the evidence/configuration paths. Discover known project captures locally and retain
existing owner choices (Mac/internal broker/INR 10,000). Add a checkout-only read-only
readiness diagnostic with explicit no-execution/no-qualification output. Chained integrity
never implies source suitability; legacy probe resets are refused, stored decoded summaries
are ignored, and ordinary candle observations never become finalized bars. Preserve bytes,
reject unsafe/changed inputs and exclusively create reports. No credentials, private keys,
network, signing, operator-root creation or arbitrary component-import loader in this tool.

Rehearse the full governed ORB execution policy with independent process supervision,
operating limits and signed TEST-ONLY roots. Record adverse partial entries/ceiling shrink,
target-flat, stop-partial/nonflat, operator STOP, counted automatic decisions and fresh
read-only account reconstruction. Keep the injected session clock and manufactured data
explicit; real OS budgets/monitor timings do not qualify actual market-day operation.

Known recordings do not establish regular-session books/finalized bars. Actual source
rights/book-clock/finalization evidence and approved component/operator provisioning remain
open. Do not turn proposed financial values or passed tests into operator approval. The
readiness report never authorizes activation. See [packet](paper-first-session-rehearsal.md)
and its dated qualification record. No runtime policy, financial default, original UI,
historical source/report/capture or actual authority is changed.

## ADR-65 — Governed ORB-15 entry ceilings and ordered bracket exits

**11 December 2026 (begun 10 December).** Add explicit `execution=True` to the captured policy, binding a new
`captured-orb15-governed-execution-v1` contract and its concrete implementation sources.
The default remains the ADR-64 signal-only policy. Whole-paise execution ticks, depth-only
liquidity and sizing stress at least as adverse as configured fill slippage are required.

Derive per-book reduce-only fill terms from the frozen range low, accepted order, actual
cumulative entry turnover/fees, cash, worst visible adverse ask and all prior ceilings.
Bound fee-inclusive stressed-stop loss, gross exposure and cash reserve independently of
available liquidity. Tick-round actual fills adversely; check the final actual fill again
before booking. Reject a zero-feasible entry or cancel its unfilled remainder at the cap.
Only actual fills/fees affect accounting; the stressed-stop exit remains hypothetical.

Reconstruct actual weighted entries at each captured PROCESS boundary. The first valid
ordered subsequent executable bid through the stop or target latches an attributable
trigger. Cancel entries before deriving a zero-allocation exit through ordinary risk/sizing;
use existing counted decisions and strict later-book execution. STOP/rate/data vetoes,
partial exits and the daily flat deadline are unchanged. Recover by recomputing each cap
at its original pre-fill boundary and rebuilding bracket/trigger state from captured
quotes and exact broker prefixes. Inspection exposes immutable evidence, never reopening.

Synthetic engineering evidence is retained in the dated qualification record. Actual source,
operator/operating and economic qualification remain open; scenario budgets cannot guarantee
realized maximum loss across a gap, missing liquidity, veto or deadline. No numeric defaults,
fee schedule, provider/account/credential operation or actual activation changes. See
[contract](governed-orb15-execution.md).

## ADR-64 — Captured finalized-bar ORB-15 signal binding

**10 December 2026.** Extend canonical LiveObservation with a required-metadata finalized
one-minute BAR_START subtype; preserve base serialization. Allowlist it in the existing
feed journal. Build a concrete bounded captured policy from accepted ASSESS records;
ordinary quotes never supply bars. Reuse the existing screen and freeze each minute at its
own close plus lag, including journaled processing in effective availability. Retain source/
venue/session/universe checks, explicit signal expiry and unmodified financial defaults.

Bind the concrete candidate adapter, signed intraday schedule, capital and actual fee
contents; a same-named custom schedule cannot silently change reference feasibility.
Independently verify candidates and suppress entry after any submitted BUY. Keep ordinary
risk/sizing, operator caps, pending reservations, STOP, later-book fills and ADR-63 daily
closeout. Pure reconstruction rederives typed sources, features and candidate suppression;
local rechaining cannot replace a captured feature claim. Source changes need newly bound
operator artifacts. No prior report or journal is migrated.

This is explicitly a signal-only component. Governed actual-entry exposure/reserve/stop-
scenario ceilings and range-low stop/weighted-entry target execution remain the next
engineering gate. Actual data/operator/operating and economic qualification remain open.
See [contract](governed-orb15-signal.md) and its dated evidence.

## ADR-63 — Signed governed intraday cutoff, liquidation and flat observation

**10 December 2026.** Add an explicit one-day schedule to the signed dispatcher policy,
requiring INTRADAY costs, captured features and the concrete sampled dispatcher clock.
Preserve the existing risk/sizing/authority and actual later-book fill path. At cutoff,
suppress new BUY candidates and cancel pending BUY remainders. Check request-specific
physical time before/after PLACE intent and immediately before booking every fill.

At liquidation time, derive deterministic zero-allocation SELL candidates from reconciled
holdings not already covered by pending SELL orders. They pass the original risk engine,
signed quantity cap, sizer and operating action budget. Current STOP and risk/rate vetoes
remain binding. Do not repeat idle attempts without changed feed/broker state. The existing
feed driver must still supply/execute qualified later books; no closing price is invented.

Independent heartbeat fences the flat deadline. The owner cancels orders and retains one
accounting-derived flat/nonflat observation; cancellation never eliminates booked shares.
Extend the existing account receipt vocabulary for the two safety actions, and verify them
under the signed intraday policy in read-only risk/account reconstruction. Replay policy
candidates and request-bound physical receipts; reject a false/missing flat observation.
Used-session reopening remains false. Source changes require newly bound grants; no old
artifact, financial setting, fee schedule, runtime dependency or UI is migrated or changed.

This is an internal-paper closeout component, not the still-open governed ORB-15 feature/
candidate binding, qualified actual feed, approved numeric operator policy or operating
lane. See [contract](governed-intraday-closeout.md) and its dated verification record.

## ADR-62 — Complete application distribution and installed-console regression

**10 December 2026.** Replace the stale explicit package inventory with regular-package
subdiscovery inside an explicit application-family allowlist. Add a frontend package marker
and only public HTML/CSS/JavaScript package data; preserve the existing sibling static path
and all existing frontend bytes. Bound the source distribution with a manifest excluding
probe/development material, local captures, credentials, caches and build outputs.

Test the distribution itself: exact source/asset membership and bytes, restricted metadata,
clean sdist-to-wheel round trip, fresh-venv isolated imports, console entry point and real
read-only HTTP behavior outside the checkout. A separate CI lane exercises Python 3.12
and 3.14 without relying on editable installation or the existing lint job. The artifact
checks are explicitly selected; the ordinary suite skips them without built artifacts.

The five initial artifact regressions fail against the old configuration. It omits 80
existing application Python files and all eight assets. Keep runtime dependency declarations,
Python support policy, financial/authority defaults, historical results and checkout-only
tools unchanged. Transient build/install environments may install existing declared runtime
requirements and build tools; the project's development environment is not modified.
Dependency locking, broader Python/test support, lint/format, typing, checker consolidation
and secret scanning remain separate gates. See [distribution contract](distribution.md).

## ADR-61 — Reproducible three-arm offline ORB-15 comparison

**10 December 2026.** Add a dedicated paired-session report through both existing public
harnesses: ORB-15, no-trade cash and first completed post-range close. The fixed-time baseline
has its own strategy/contract identity and shares the range-low bracket, sizing caps, costs
and execution policy. Preserve the default screen and strict generic comparator. Retain
failed arms; score only completed flat sessions net of booked fees. Bind common inputs and
detect changes between arms. Index quote arrivals without changing admission/liquidity rules.

Structural preflight never qualifies source rights, independent timestamps or operation.
An explicit canonical-JSON CLI uses the existing research artifact store, no-overwrite output
and input/report hashes; no API, broker activation, dependencies or policy defaults are added.
Both public paths retain risk/journal refusals. The owner confirms permitted history and
recorded quote/book-time evidence are still pending. No actual economic comparison, paper
session, strategy promotion or AI/MCP connection. See [evaluation contract](orb15-evaluation.md).

## ADR-60 — Compose ORB-15 with frozen prefixes and actual-entry range-low brackets

**6 December 2026.** Reuse the existing advisory screen as an opt-in research candidate
producer for both existing public harnesses. Bind instrument/source/plan, add fixed minute
close-plus-lag decision clocks, and independently verify the emitted candidate's consumed
prefix before admission. Missing/late required minutes fail; later revisions cannot rewrite
an earlier selection. Pin the range low as stop and recompute tick-rounded targets from
actual weighted entry fills. Add explicit shared-cost stop-scenario, exposure and cash-reserve
caps; accepted entry share ceilings can only shrink. Refuse unused entry quantities once
that ceiling is reached. Modelled loss is a scenario, not a guarantee against gaps.

Keep existing pipeline risk/sizing vetoes, fees, delivery/generic intraday identities,
UNKNOWN feed denial, original frontend and historical records. The new research callable
has no broker/authority handle and is not a promoted or governed strategy. ORB receives a
separate version label; no dependency or financial/authority default changes. No actual
source evaluation, paper session, AI/MCP or profitability claim. See `orb15-composition.md`.

## ADR-59 — Explicit offline intraday execution in both public harnesses

**6 December 2026.** Add an opt-in single-session/single-instrument arrival-clock replay
through `ResearchHarness` and `PipelineHarness`, with known completed-bar availability
and separate subsequent canonical book quotes. Require explicit calendar/session/tick,
book-age, participation, slippage and bracket policy. Reject unknown evidence; replayed
books cannot replenish liquidity. Reprice and reduce entry quantities at execution;
pipeline risk/sizing rechecks retain existing vetoes and reservations. Shared INTRADAY
costs accrue per order across partial fills. Stop/target decisions use ordered observed
bids; execution still requires a later book. Refuse remaining entries at cutoff/trigger;
fail if square-off is not flat by the explicit deadline. Book-time age governs marks.

Keep default delivery identities and broker calls compatible, default INTRADAY refusal
without the explicit contract, the actual-feed UNKNOWN fence, original frontend and
historical artifacts. Intraday runs receive separate version labels. No dependency,
fee schedule, approved risk policy, operator grant or live broker change. This is an
offline simulated adapter, not the governed internal-paper composition. ORB-15 strategy
integration/stop geometry, qualified real data, actual session setup and AI/MCP remain open.
See [intraday execution contract](intraday-execution.md) and dated qualification record.

## ADR-58 — Decode session extensions with deny-only admission and reconnect reset

**5 December 2026.** Extend the existing Upstox decoder to the current official StatusInfo,
CAS/pre-open maps, wrapped indicative price, indicative quantities and eligibility fields.
Validate known wire types, preserve nested/map-entry unknown bytes and reject duplicate
singular/map fields rather than allow later bytes to erase an auction marker. Record a
neutral status scope and provider transition time separately from local receipt time.

Retain ADR-57's lifetime UNKNOWN fence even for recognized extensions and indicative-only
quote updates. Decoding does not qualify instrument membership, status expiry, transitions,
calendar, source rights or executable liquidity. Missing proto3 eligibility is not false.
Malformed frames deny cached readiness immediately. Reconnect discards segment state but
does not clear any denial fence. Mapper configuration v3 binds the new semantics; old
journals are not rewritten. No dependency, risk, fee, authority or frontend change.
See [session-extension contract](upstox-session-extensions.md). Intraday square-off and
AI/MCP research orchestration remain separate implementation/qualification work.

## ADR-57 — Actual observations in the existing frontend; unknown auction-session fence

**4 December 2026.** The owner requests actual provider data in the existing NetOS UI,
and explicitly rejects a separate new webpage. Reuse the original command-centre controller,
views, ring, navigation and stylesheet. Remove the temporary standalone live page. A fixed,
read-only artifact endpoint supplies actual observations; a bounded tools-layer collector
holds credentials and only performs provider market-data GET requests. Existing recorded
runs keep their replay/evidence labels. No order endpoint or AI activity is invented.

Actual Upstox HTTP 200 and WebSocket traffic establish connectivity only. Groww's token
request returns 403. Source permission remains open. The real closing-auction capture
reproduces a boundary defect: old mapping treats segment NORMAL_OPEN as REGULAR despite
unmodelled CAS MarketInfo fields. Configuration v2 latches UNKNOWN after any unmodelled
session extension for that mapper lifetime, including extension-only and later segment-only
updates. Preserve raw unknown fields and immediately emit a deny-session event. No rule
exception, automatic qualification, new dependency or financial-policy change.

Conservative limitation: all configured India quotes can be blocked even where CAS is not
applicable. Proper status/eligibility/transition support needs a separate qualified contract;
do not erase unknown fields, restart to regain permission or assume auction fills. Full
intraday execution/square-off and signed operator-session composition remain open. See
`live-market-observation.md` and the dated qualification report. Revisit before trading
influence, AI/MCP execution access or wider deployment.

## ADR-56 — Intraday exploratory feasibility screen (4 December 2026)

**Trigger.** Owner selected ₹10,000 virtual capital, this Mac, the internal broker and
intraday research. Monthly momentum does not satisfy that horizon; `ResearchConfig`
explicitly rejects INTRADAY because square-off is unmodelled.

**Decision.** Define one exploratory ORB-15 candidate and a pure advisory screen in
`research/intraday_screen.py`, composed by `tools/research_intraday_candidate.py`.
Reuse canonical `MarketData`, `VersionedObservation`, `AvailabilityLedger` and shared
`CostModel`. Freeze each usable minute at its own close plus explicit lag; fail required
gaps and never substitute ingestion time or final revised history. Estimate fee-inclusive
integer affordability and hypothetical stop/target scenarios at a reference close. The
screen emits no CandidateTrade, order, fill, account P&L, risk configuration or grant.
Reports cannot establish profitability, verify declared real input or authorize execution.
No dependency, packaging, fee schedule, live strategy or architecture rule changes.

**Alternatives.** Relabel the monthly strategy as intraday, bypass the harness refusal,
or create an independent optimistic backtester: rejected. An explicit intraday extension
through the existing harness needs its own execution/calendar/exit contract and regressions.
No parameter search or live integration is justified by this feasibility experiment.

**Evidence/limits.** Timing/revision poisoning, gaps, unknown availability, invalid bars,
fee-inclusive capital/loss bounds and immutable reproducible CLI reports are tested.
The synthetic 49-share example exceeds the proposed ₹100 budget under 25-bps stress.
This is arithmetic, not returns. Proposed limits remain unapproved; original blank worksheet
is preserved. See `intraday-research-proposal.md` for the next experiment and stop criteria.
This decision must be revisited before any trading influence or execution support is added.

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

## ADR-40 — Signed operator controls at an explicit paper boundary (1 December 2026)

**Problem.** Governance remained empty; raw simulation adapters had no operator session
authorization or durable stop contract. Existing lifecycle halts are not operator identity.

**Decision.** Add a separate `GovernedPaperBroker` around the existing internal paper
engine, backed by read-only `PaperSessionAuthority`. A pinned RSA public key verifies
SHA256/PKCS#1 signed, sequenced, hash-linked `AUTHORIZE`/`STOP`/`REVOKE` commands. A grant
binds session, private INR paper mode, instruments, explicit quantity cap, config hashes
and validity window. No default key, grant, limit or signer is installed. The broker hash
includes actual rate-schedule contents through `IndiaNeutralCostModel.schedule_content_hash`.

Re-read controls before each placement/retry and tick. Shared permission/action locks
serialize against exclusive operator appends. An observed stop/expiry/revocation cancels
resting remainders on the next trusted-time call, while original fills and reconciliation
remain available. A startup `preflight` grants no cached permission. Failed verification,
missing/corrupt files, mismatched config or clock and exceeded signed scope block execution.
Errors after acceptance retain uncertain-outcome semantics. Admission evidence binds actual
orders/fills to the signed control head and is exposed separately from the underlying
execution-model reports. Raw research adapters and their historical artifacts stay intact.

Keep signed command history under atomic replacement plus POSIX advisory locks; readers
never create/repair state. Require a trusted minimum control-head receipt on restart and
retain observed heads in-process to detect rollback/forks. Bound control history to 256
commands/1 MiB, reserving a final slot/8 KiB for a stop. Do not prune evidence automatically.

**Limits.** This is the first F01/F16 component, not complete Phase 3. Non-broker hashes,
current head/key provisioning, trusted clock, OS isolation and full runner composition
remain operator/deployment responsibilities. Coherent rollback with a stale external head
cannot be detected. A failed stop write is not an acknowledged stop. Control locks do not
establish exclusive trading-session ownership. Broker/portfolio/feed/fee/admission state is
not durably restored here; restart during an active grant is not a qualified session.
No autonomy promotion, production numeric policy, provider/broker connection or paid-service
authorization is added. Exact schemas, trust boundaries and acceptance evidence:
`governed-paper-authority.md` and the newest `remediation-progress.md` entry.

## ADR-41 — Exclusive paper ownership and conservative restart gate (1 December 2026)

**Trigger.** Two guarded broker instances using the same valid grant both accepted
orders, and a newly empty broker accepted after another instance partially filled an
order. Both initial public-boundary regressions failed. Signed operator history alone
did not establish session ownership or recovered financial/execution state.

**Decision.** Require a matching acquired `PaperSessionLease` for every guarded mutation
and preflight. One nonblocking exclusive POSIX lock spans the owner's lifetime in the
operator-configured canonical paper-ledger root. Bind one broker/process/execution thread
to the lease; reject inherited, released, mismatched and replaced-file capabilities.
Fork-child close must not unlock its parent. Other threads cannot act or close ownership.

Record `OPEN` on acquisition and `DIRTY` before any possible broker mutation (including
quote consumption, time advancement, cancellation and rejected/duplicate attempts).
Use atomic replacement plus mandatory directory fsync; failure poisons the capability
before action. An unused orderly close may return to `FRESH`; used close records
`RECOVERY_REQUIRED`. Process death releases the lock but not uncertain state. Fresh
acquisition refuses OPEN/DIRTY/RECOVERY_REQUIRED; there is no automatic reset or recovery
verdict. Check exact identity, marker revision/content and lock/root inode before actions.
Bound the marker read to 16 KiB and reject duplicate fields/symlinks/nonregular files.

Use `signed-private-paper-session-v2` and `exclusive-paper-session-v1` in model/config
identity. Historical raw simulators and fee schedules remain unchanged. Authority-only
test fixtures use explicitly separate synthetic ledgers; ownership/crash tests share a
canonical root and use real subprocesses, process termination and fork behavior.

**Limits.** This is a restart refusal, not durable broker/portfolio/feed recovery. Orders,
fees, consumed quotes, fills, lifecycle/portfolio/admission evidence still need recoverable
journals and reconciliation before reopening. Scope is one trusted root, with no global
account/root registry. Coherent filesystem rollback, OS isolation, distributed-filesystem
semantics, real power loss, complete runtime composition and independent scheduling remain
unqualified. No actual operating session/grant/key was installed. See
`paper-session-ownership.md` and the latest remediation progress for evidence and stop criteria.

## ADR-42 — Durable paper action evidence and read-only reconstruction (2 December 2026)

**Trigger.** ADR-41 blocks potentially used restarts, but orders, consumed quotes,
cumulative costs and admission evidence had no durable reconstruction contract. Initial
acceptance tests failed collection because the durable component did not exist. This was
an omission, not a bypass of the restart block.

**Decision.** Add opt-in `DurablePaperBroker` with its own signed config identity and a
protected execution-step hook in the in-memory governed component. Fsync a typed,
hash-linked INTENT before each outer action and EFFECT before success. Include exact
input/result, pre/post state hashes and admission evidence. Nested clock/cancellation
calls share the action. Preserve exact money, whitelist input decoding and disable
undeclared fault hooks. Bound storage, reserve effect capacity and never prune or repair.
Failed actions/writes poison execution; uncertain errors do not assert that no order exists.

Use the canonical ledger's exclusive lock for initialization and offline inspection.
Initialization requires FRESH and no existing stream; construction never repairs or
attaches to used evidence. Read against an explicit externally retained head; reject
unpaired intents. Replay complete pairs into a new engine, compare every result/state
and derived admission set, then verify the ledger from fills. Return read-only queries.
Keep the recovery marker blocked; no reset, execution capability or reopening verdict.
Raw engines, in-memory APIs, numeric policies and historical results remain intact.

**Limits.** Broker reconstruction is not joint lifecycle/portfolio/feed recovery.
Historical receipts do not independently reverify operator signatures. External anchors,
coherent rollback protection, OS/root isolation, scheduling and operational storage
qualification remain open. Exhaustion/failure can block cleanup mutations too; original
reports remain queryable. No operating lane is qualified. See `paper-execution-journal.md`.

## ADR-43 — Joint paper lifecycle/portfolio recovery without reopening (2 December 2026)

**Trigger.** ADR-42 could reconstruct a fresh broker but did not recover approval use,
lifecycle ingestion or portfolio settlement. Existing settlement tests retained the broker
in memory. Initial new acceptance collection failed on the absent composition component.

**Decision.** Add opt-in `PaperSettlementCoordinator` in the simulation leaf, receiving
an already governed durable broker, explicit rule version and clock. Keep research and
execution imports separated and add no governance import or permission writer. Persist
paired lifecycle/portfolio snapshots in bounded hash-linked atomic records with mandatory
directory fsync. Pin each record to its broker journal head. Write approval/key intent
before submission; preserve candidate portfolio state and fill-id application receipts
across every subsequent crash boundary. Refuse existing/used-ledger initialization and
observed live rollback/outside broker mutation. Failures poison the coordinator.

Inspect under one exclusive recovery guard with external receipts and original sizing
requests. Restore canonical lifecycle/portfolio snapshots, verify consumed approvals and
all existing effects against broker evidence, replay uncertain outcomes without resending,
and settle missing effects exactly once. Preserve actual cross-order execution chronology;
the existing query groups fills by order and is unsuitable as a settlement sequence.
Check final cash/positions/cost basis and lifecycle state. Return read-only evidence;
retain halts and the normal restart block. No automatic reset or reopening API.

**Limits.** This is joint broker/lifecycle/portfolio accounting recovery. Feed-quality and
pending-risk reconstruction, actual config derivation, current-authority restart approval,
root/receipt/clock/key trust, scheduling and complete runtime qualification remain open.
Historical receipts are not current permissions or independent signature verification.
No numeric policy, historical result or existing checkpoint API changed. Schema, tests,
failure/capacity and trust limits: `paper-settlement-recovery.md`.

## ADR-44 — Reconstruct pending paper reservations from reconciled evidence (2 December 2026)

**Trigger.** ADR-43 restored settled accounting and original approvals, but exposed no
reservation contract for the remaining order book. Financial agreement alone did not
establish the pending inputs needed by the risk engine and whole-book sizer. Initial
new acceptance collection failed on the absent reservation module; the restart block
remained intact.

**Decision.** Derive read-only reservations from jointly reconciled lifecycle records,
original requests and replayed broker statuses. Retain both journal heads, approval/key
bindings, remaining whole-share quantities and active halts. Match every status and
request; refuse incomplete/unresolved quantities. Release only confirmed terminal or
confirmed absent/rejected outcomes. Reserve BUY cash/exposure across the whole book;
SELL encumbers settled shares and supplies no cash/exposure credit until booked.

Require explicit positive finite Decimal reference marks, aware UTC evaluation/availability
times, nonempty evidence IDs and a positive supplied maximum age. Fail on missing/stale/
future marks, over-encumbered shares or pending BUY notional above reconciled cash. Return
frozen records and copied inputs for existing RiskContext/SizingInputs APIs. Do not add a
second mutable reservation store, alter numeric/fee policy, issue approval, clear a halt,
write evidence or grant execution. Successful queries keep reopening disallowed.

**Limits.** Marks are external valuation inputs, not recovered feed readiness, guaranteed
execution prices or future cost coverage. Original full sizing requests and both external
receipts are still mandatory for joint inspection. Feed-state recovery, actual config
binding and a current-authority reopening gate remain open. Fresh-process crash checks
qualify a component on the working tree; no operational lane is qualified. See
`paper-pending-reservations.md` and current remediation progress for tests and boundaries.

## ADR-45 — Durable feed decisions and consumed-event reconciliation (2 December 2026)

**Trigger.** Joint accounting/pending-risk reconstruction preserved broker liquidity guards
but did not reconstruct the feed quality engine, transport supervisor, quote coverage or
the evidence admitting each execution tick. Initial acceptance collection failed on the
missing feed-recovery component; the used-session restart block remained intact.

**Decision.** Add opt-in India-paper `PaperFeedCoordinator` around a new settlement
coordinator and fresh feed components. Bind explicit quality/supervisor/mapper and execution
quote configuration. Mark ownership used before feed evidence changes. Journal exact raw
inputs and pre/post decisions in bounded fsynced INTENT/EFFECT pairs. Keep quality health,
transport/quote readiness and executable-book eligibility distinct. Bind mapped quotes to
their exact captured frame; route eligible quotes through existing signed durable execution
and settlement. Never turn metadata redelivery into another liquidity budget.

Inspect broker, accounting and feed histories under one ownership guard and external head
receipts. Replay fresh components, comparing every result/state and cross-history anchor.
Require exact broker TICK/time/fill agreement for each feed execution and feed coverage for
every broker TICK. Preserve broker consumed identities, aliases and book-time guards. Refuse
incomplete intents/config mismatches/uncertain effects, retain halts, write no evidence and
return copied diagnostics plus the read-only accounting view. Keep reopening disallowed.

Compare encoded configuration/results canonically, preserving type differences such as
JSON `false` versus `0`. A rehashed-history regression reproduced Python equality accepting
that substitution during result comparison; canonical hashes reject it. Enforce the
opening-header capacity on reads as well as initialization.

**Limits.** This is a component, not a provider session or full governed runtime. Mapper
fingerprints and processing time are caller-provisioned inputs. Actual artifact-to-authority
hash derivation, current-authority startup/reopening, independent scheduling, trusted roots/
receipts/key/clock, coherent rollback and operational storage qualification remain open.
Incomplete feed evidence can refuse inspection while accounting alone remains inspectable;
no repair/reset policy is introduced. Numeric/fee policies and historical artifacts remain
intact. See `paper-feed-recovery.md` and current remediation progress for schema and checks.

## ADR-46 — Actual artifact binding and read-only startup reconciliation (2 December 2026)

**Trigger.** Joint recovery reconstructed durable accounting, pending risk and feed admissions,
but accepted caller-declared role hashes and had no current-authority startup verdict.
Initial new acceptance collection failed on the missing startup module; reopening stayed blocked.

**Decision.** Derive strategy/risk/sizing/data role hashes from actual configured components,
typed JSON and bounded local source artifacts. Add descriptors for existing baseline strategies
and the real mapper; retain existing broker configuration and risk-rule hash policies. Hold
ledger ownership then current control locks across all three fresh recovered histories.
Recheck unchanged configuration and current expiry at completion; deny STOP/revocation,
unhealthy feed, halts, unreconciled reservations and current scope/risk violations. Derive
marks from captured execution-eligible quote evidence. Return copied immutable metadata,
no lease/write/halt clearance, and always `execution_reopen_allowed=False`.

**Limits.** Descriptors/objects, clock, keys, external receipts and roots remain trusted.
Local source identifiers do not attest bytecode, transitive dependencies or OS isolation.
This is point-in-time reconciliation, not fresh-order approval or complete RiskContext.
Used-session reopening, a fresh per-action governed composition and operational qualification
remain open. No numeric/fee policy or historical evidence is changed. Forty synthetic tests,
fresh inspector processes and all configured checks are recorded in remediation progress.
See `paper-startup-reconciliation.md` for contracts, bounds and explicit stop criteria.

## ADR-47 — Fresh per-action governed paper composition (2 December 2026)

**Trigger.** Signed artifact binding and read-only reconciliation did not compose strategy,
risk/sizing and current feed/settlement at a fresh action boundary. Lower component APIs
could still accept caller approvals/requests. New acceptance collection failed on the
missing fresh-session module; used-session reopening remained blocked.

**Decision.** Add opt-in FreshPaperSession over actual bound components and an already acquired
unused lease. Invoke the strategy internally; derive signed universe, reconciled portfolio,
captured eligible marks, whole-book pending reservations, observed peak/latch and rolling
submission history. Evaluate actual risk then sizing; cap approval by signed quantity with
control evidence. Recheck configuration/current permission on every action, after strategy,
for each candidate, after sizing and even empty cycles. Hold ledger/control locks across
bounded final actions; retain existing broker authority/replay gates. Permit safety-only
reconciliation/cancellation after denial; latch wrapper failure and refuse concurrent work.

**Limits.** This qualifies a stable sampled-clock synthetic component, not datetime.now-based
scheduling. Peak/rate/universe memory cannot be reset through public API, but is not yet a
durable restart contract; used-session reuse remains forbidden. Feature snapshots and Python
objects remain trusted; no full feature/source or veto/no-trade decision journal is added.
A bounded clock/STOP dispatcher, provisioning/isolation, coherent rollback and operational
qualification remain open. Financial numeric/fee policies and historical results are unchanged.
See `fresh-paper-session.md` and current remediation progress for acceptance evidence.

## ADR-48 — Bounded sampled dispatch and independent STOP heartbeat (3 December 2026)

**Trigger.** FreshPaperSession required a stable injected sample and an external heartbeat;
a stalled strategy could delay STOP reconciliation and no clock dispatcher fenced late work.
Initial new acceptance collection failed on the missing dispatcher component.

**Decision.** Acquire/use/close the unchanged thread-bound lease on one dedicated worker;
queue at most one command and reject concurrent callers. A separate read-only watchdog probes
current controls/configuration/time and sets a sticky fence, never mutating through the lease.
Use a fixed per-action logical sample plus actual UTC/monotonic deadline checks. Recheck after
control I/O, durable intents and immediately before fill booking, including actual-time feed
eligibility. Use same-trust read-only authority views for independent clock domains; preserve
all grant/signature/anchor and backwards-clock checks. Build trusted features for the owner's
exact sample. Drive TTL/STOP/expiry without quotes, skipping durable no-op heartbeats.

A real bounded caller wait also fences frozen-time stalls. Late work must recheck before new
risk. Only the owner confirms pending cancellation; unresolved/poisoned evidence keeps it
unconfirmed. Close cannot steal a stalled owner's lease. Used-state restart remains refused.

**Limits.** Timing bounds/clocks remain trusted bootstrap inputs; physical gate receipts and
complete peak/latch/rate/decision provenance are not yet durable. Python cannot preempt stuck
filesystem/critical primitives safely; already underway effects can remain uncertain. No hard
real-time stop, complete cleanup, process/OS attestation or operational qualification is
claimed. All financial numeric/fee policies and historic artifacts remain intact. See
`paper-dispatcher.md` and remediation progress for 31 acceptance cases and configured checks.

## ADR-49 — Durable observed risk memory and physical gate receipts (3 December 2026)

**Trigger.** ADR-48 held observed peak/latch/rate/universe state only in memory. Actual
dispatcher timing bounds were unsigned bootstrap inputs and physical checks were not
durable. Fresh risk-memory acceptance initially failed on the missing inspector module.

**Decision.** Bind the actual dispatch timing/source policy into the signed data artifact.
The owner writes bounded risk action INTENT before action/factory work, buffers observed
valuation/rate/universe/physical gate events with broker/settlement/feed heads, then fsyncs
EFFECT before success acknowledgment. Capture the physical UTC/monotonic sample/checks and
exact signed control window/key/scope. Record real TTL/cancellation actions, skipping no-op
polls. Bound records/events/bytes and refuse exhaustion without pruning.

Read-only inspection retains ledger/control locks, validates all four external minima,
reconstructs fresh accounting/feed objects and independently replays prefixes to derive
marks/equity. Derive peak/latch, configured rolling rates and signed universe memory; verify
physical budgets/windows and complete cross-journal coverage. Return immutable evidence,
never execution. Risk-evidence failure fences admission but allows owner safety cancellation
through intact lower accounting; cleanup cannot fabricate a complete risk record.

**Limits.** Observed peaks are eligible component observations, not continuous market maxima.
Physical timestamps remain trusted-clock observations without independent time attestation.
Full feature/source/candidate/risk/sizing/veto provenance, coherent rollback of all trusted
roots/receipts, operating capacity and external supervision remain open. Used-session
reopening stays blocked. This supersedes ADR-48's unsigned timing-policy/durable observed-
memory omissions, preserving its stop/ownership contract. Financial/fee policies and
historical inputs remain intact. See `paper-risk-memory.md` and remediation progress for
42 synthetic cases, fresh-process/SIGKILL evidence and the full configured checks.

## ADR-50 — Captured-observation features and complete decision traces (3 December 2026)

**Trigger.** ADR-49 reconstructed observed risk memory, but snapshots/factories were caller
inputs and successful cycles did not retain every candidate, risk veto and sizing/no-trade
outcome. Initial acceptance collection failed on the absent captured-feature module.

**Decision.** Add an opt-in concrete CapturedFeaturePolicy to the signed data artifact,
binding configured context/momentum builders and their local dependencies. Build features
inside the owner from the checked feed prefix's quality-accepted canonical observations.
Require event/availability/ingestion/publication/processing time at or before the cycle;
retain accepted revisions and exact source hashes, reject ambiguous sources and refuse
history-cap exhaustion without pruning. Do not synthesize bars from mapped quotes/candles.
Strict sessions refuse caller snapshots/factories. Startup inspection accepts actual
dispatch/feature policy bindings without returning an execution permit.

Within the existing risk action pair, capture features, complete ordered candidates, every
risk context/check/verdict and approved sizing input/result, then final submission/no-trade
outcomes. Record absent sizing after veto and empty candidate output explicitly. Preserve
existing physical gates, pending reservations, signed quantity caps and settlement semantics.
Read-only recovery independently rebuilds features/strategy output and derives risk/sizing
inputs from verified prefixes, checking exact outputs and original submission bindings.
Return immutable traces; legacy caller-feature sessions remain explicitly unqualified for
captured-feature provenance. Used-session reopening remains blocked.

**Limits.** This establishes local captured-observation provenance and complete successful
decision-cycle evidence, not independent source-time/finalization attestation, operating
market-data qualification or long-term corporate-action history. Interrupted cycles remain
incomplete; no successful no-trade outcome is fabricated. Arbitrary stateful/external custom
strategies can fail deterministic reconstruction. Coherent rollback, account/root mapping,
external supervision and operating capacity remain open. Financial/fee policies and historic
inputs are unchanged. See `paper-decision-provenance.md` and remediation progress for the
50 new synthetic acceptance cases and exact verification evidence.

## ADR-51 — Operator account-to-ledger binding and retained action receipts (3 December 2026)

**Trigger.** ADR-50 reconstructed captured features and complete local decisions, but exclusive
ownership protected only one supplied ledger directory. Reusing an account label with another
root could start empty risk state. Initial new acceptance collection failed on the absent
account-binding module.

**Decision.** Add an opt-in concrete AccountLedgerPolicy to the signed data artifact. The
operator provisions an already signed immutable mapping from account/currency to canonical
ledger path/inode and exact session/configuration identity in a separate registry namespace.
Use one account slot independent of session/key/root, and hold its nonblocking exclusive lock
before ledger/control locks. Runtime has only the public verification key. Persist START
before ledger acquisition, initial four-head bootstrap, then bounded external INTENT/EFFECT
receipts around each local risk action, and CLOSE after final reconciliation/ledger close.
Require an externally retained account minimum. Refuse used claims, second roots/writers,
missing/changed evidence and capacity exhaustion without reset, pruning or rotation.

Read-only account inspection requires a closed history, reconstructs all four local journals
using account-derived minima, and compares every recorded prefix, action and final suffix.
Return immutable account/risk evidence, never execution. Disk/receipt failures fence new risk
while allowing owner safety cancellation through intact lower accounting; cleanup cannot
complete missing evidence. Direct strict FreshPaperSession requires its owning account
capability. Legacy policy-free paths remain explicitly unqualified for account binding.

**Limits.** Operator namespace/key/root/clock provisioning and independently retained receipts
remain trusted. This is separate local storage, not independent time attestation or OS/process
isolation. Coherent rollback of all trusted roots/receipts, explicit migration/recovery policy,
external process supervision, operational capacity and provider/history qualification remain
open. Used-session reopening stays blocked. Financial/fee policies and historical artifacts
are unchanged. See `paper-account-binding.md` and remediation progress for APIs, exact tests,
fresh-process inspection and SIGKILL evidence.

## ADR-52 — Owner OS-clock deadlines and independent process fault matrix (3 December 2026)

**Trigger.** The caller/watchdog supplied a real wait bound, but owner gates still depended
on injected clocks. Four new contract tests reproduced real overruns without those other
threads; later tests reproduced a late evidence-commit acknowledgment and idle heartbeat
renewal with frozen injected time. Full-process SIGSTOP disables every in-process observer.

**Decision.** Bind `paper-dispatch-policy-v2` and `time.monotonic` into signed actual data
configuration. Sample OS time before initial clock I/O; enforce the same configured action
budget through owner permission, final market validation, receipt work and final evidence
acknowledgment. Recheck current authority after commits without extending the completed risk
pair. Post-commit denials retain `outcome_may_exist=True`, including fence/expiry/clock
failures. Track OS active-action and successful-heartbeat age, including delayed probes, so a
resumed owner refuses stale permission without depending on caller/watchdog scheduling.
Record and independently validate three canonical OS-monotonic samples in every v2 dispatch
receipt; keep all UTC/injected-clock and historical signed-window checks.

Use an independent synthetic parent/child supervisor matrix with kernel-confirmed SIGSTOP,
SIGCONT, SIGKILL, signed test STOP, durable intent/effect boundaries and blocked STOP writers.
Preserve both ownership locks while stopped; no supervisor can confirm cancellation by
borrowing a lease or killing the child. Late commits retain actual effects and incomplete
evidence. Read-only reconstruction remains non-executable and used-session reopening blocked.

**Limits.** This qualifies local synthetic process boundaries, not a production supervisor,
OS isolation, independently attested clocks, actual blocked fsync/power loss, distributed
storage or real provider sessions. No signing key is delivered to the child; the test parent
retains a TEST-ONLY operator key. Production denial transport/receipts, trusted provisioning,
capacity and operating qualification remain open. Financial/fee policy and historic artifacts
are unchanged. See `paper-process-supervision.md` and remediation progress for the precise
matrix, v2 provisioning change, checks and cumulative delta.


## ADR-53 — Operator-bound deny-only process supervision (3 December 2026)

**Trigger.** ADR-52 qualified a disposable test parent, not a runtime denial channel.
Initial acceptance collection failed on the absent monitor module. A new regression also
reproduced direct FreshPaperSession construction omitting a signed supervision capability.

**Decision.** Add a stdlib-only local POSIX monitor using an inherited anonymous pipes, public
session/configuration binding and bounded sequence/challenge acknowledgments. Sign opt-in
dispatch v3 with monitor source, canonical receipt root/device/inode, progress/response bounds,
channel identity and exchange capacity. Claim one process/session/clock capability. Require
it at direct composition and every permission boundary; keep all existing authority/risk/
quote/account checks. BEGIN fixes an action deadline which watchdog traffic cannot extend.
EOF, monitor death/stall, invalid/replayed progress, root/config changes and exhaustion deny
without restart or additional writers. Preserve post-commit possible outcomes.

Exclusively create/fsync a single-use start binding and terminal denial observation outside
control/account/ledger roots. No supplied private key, broker lease or execution capability.
Read-only inspection never confirms cleanup or grants execution. V3 risk receipts retain
exact CHECK acknowledgments and validate binding/schema/digest/sequence during reconstruction.
A runtime monitor retains denial while its whole owner is stopped; a killed owner yields
only a disconnection observation. The legacy STOP-writer test now bounds a reproduced race
where SIGSTOP also froze a shared control lock: a requested STOP remains uncommitted until
append returns, and the owner's original budget must expire before resumption in that case.

**Limits.** Local same-user processes are not privilege isolation, authenticated external
storage, timestamp attestation or coherent rollback protection. Monitor death may leave no
terminal receipt; EOF/timeout still denies. No production limits, real provider/operator
session, signing-key distribution, migration/reopening, automatic restart or operating lane
is qualified. Financial policy and historical artifacts are preserved. Exact tests/results
are in remediation progress; provisioning, transport and evidence limits are in
`paper-deny-supervisor.md`. Next is a bounded synthetic capacity/STOP-latency soak.


## ADR-54 — Bounded capacity qualification and durable cancellation batch (3 December 2026)

**Trigger.** A 12-cycle synthetic supervised workload reproduced excessive peak-memory growth
and STOP cancellation exceeding its predeclared two-second limit. A test failed on identical
settlement checkpoints consuming another record. Checkpoint reuse fixed the observed memory
breach but the same STOP profile still failed. A two-order cancellation regression demonstrated
one INTENT/EFFECT pair per order instead of one bounded safety operation.

**Decision.** Reuse a settlement head only when ownership and durable history still validate,
and broker head, lifecycle and portfolio are all identical. Changed broker prefixes still
append; existing records are never removed. Add owner-only `CANCEL_ALL` with one broker
INTENT/EFFECT pair around the existing per-order cancellations, followed by normal settlement.
No heartbeat/expiry, fill, fee change, new-risk authorization or raised capacity is involved.
An exception between cancellations keeps an open intent and poisons execution; read-only
reconstruction refuses uncertain broker evidence. Complete batches replay every cancellation
and preserve original fills/fees/cash. Keep individual cancellation and HALT semantics intact.

Advance the durable broker policy to `durable-governed-paper-v2` and include broker/settlement
source fingerprints in actual signed configuration. New code requires new artifacts; no
historical grant or journal is rewritten, migrated or silently upgraded.

Add an offline development-checkout tool with explicit numeric limits, disposable signed
fixtures, v3 monitor, capacity metrics, duplicate conservation, unchanged idle histories,
independent STOP writer, original-owner cancellation and read-only closed-account inspection.
Reports preserve failures. Total wall/RSS budgets include startup through cleanup. Quota
profiles qualify expected refusal without claiming complete accounting. TEST-ONLY private
keys are generated outside retained output and deleted; no provider/account credentials or
new runtime dependency are introduced. The existing atomic serializer remains unchanged.

**Evidence and limits.** Same-bounds normal rerun passes: 60 actions, 27.846 seconds total,
73,203,712 bytes owner peak-RSS growth; STOP fence 0.090 seconds, cancellation 1.045 seconds.
Monitor-quota and actual 512-record risk-cap exhaustion refuse safely. Exact checks and failed
runs are recorded in remediation progress and `paper-capacity-qualification.md`. This is
short synthetic engineering evidence, not a production latency/throughput guarantee, leak
test, full-day capacity rating or operating-lane qualification. No used-account reopening,
automatic rollover, coherent-rollback policy, host trust or provider rights are established.
Next: operator-bound first-session preflight and actual feed qualification under explicit
limits. Phase 3 remains PARTIALLY COMPLETE.


## ADR-55 — Operator preflight and signed session operating bounds (4 December 2026)

**Gap.** ADR-54 qualified a short synthetic capacity profile. There was no explicit bound
on total dispatch count/session elapsed time or reserved operational headroom. Existing
signed instruments, risk/sizing, grant expiry and account ownership remain authoritative;
none of those supplies the missing operating envelope. Initial acceptance collection failed
on the absent operating/preflight module. The owner confirms Upstox intended-use permission
and an active-market capture are both still pending.

**Decision.** Add opt-in operating policy to signed v3 dispatch: OS-monotonic session duration,
started-action count, local-fence-to-cancellation budget, history/monitor reserves, minimum
filesystem free bytes and separate canonical root/device/inode/UID pins. Require account,
features and supervision. Repeat fresh account/ledger/current-authority inspection on the
owner before claims. Refuse busy control locks nonblockingly and preserve unused evidence
after a failed bootstrap wait. No advisory report is an execution capability.

Read-only preflight rederives the actual dispatcher/component policy, verifies signed
account mapping and retained minima under account -> ledger -> controls guards, requires
fresh evidence and measures permissions/headroom without mutation. Report execution and
operating qualification fields are fixed false, with external trust/permission/capture gates
explicit. Exclusively create/fsync reports; never overwrite an existing one.

Enforce duration on owner permission checks, including after slow I/O, and independently on
the watchdog. Refuse the next action beyond the count before another risk intent. Check
existing storage caps/reserves and monitor headroom before/after actions without increasing
limits. Post-commit loss preserves effects/possible outcomes and incomplete evidence. Owner
safety maintenance/cancellation never resets the budget. Distinguish confirmed cancellation
from within-budget confirmation; record late confirmation truthfully. No process/IO preemption
or hard real-time guarantee is claimed.

Retain canonical budget-start/action-index observations in risk dispatch receipts and check
shape, types, elapsed bound and contiguous count during read-only reconstruction. Extract
the sampled clock to an acyclic leaf module and bind that source too; dispatcher aliases
preserve existing API imports. A checker-detected import cycle was fixed without weakening
architecture rules. Four tests using `object.__new__` explicitly set the legacy no-budget
field after six failures; production never falls back to an absent field. Financial/fee
policies and historical records stay intact; new code needs new bound artifacts.

**Evidence and limits.** Synthetic first-start/partial-fill/duplicate/STOP/close and a fresh
Python read-only inspection pass. Standalone request-to-cancellation 0.111 seconds,
local-fence-to-cancellation 0.060 seconds; six admitted actions, conserved finances, complete
receipts and reopening false. Tests cover actual policy omission/change, permissions/root
replacement, symlinks, minima, locks, expiry, action/time limits, slow permission I/O,
headroom losses before/after commit, late cancellation, eight rechained budget mutations
and delayed bootstrap. Exact checks: remediation progress and `paper-operator-preflight.md`.

Phase 3 remains PARTIALLY COMPLETE. Local UID/mode/inode/hash checks do not establish ACLs,
isolation, key custody, independent retention or coherent rollback. Reserves are observations,
not guaranteed disk allocation or growth forecasts. The planning worksheet has unknown
operator fields and is not executable configuration. No real provider/operator session,
credential, private-key distribution, deployment or paid-service release is performed.
Next: actual operator inputs/host preflight and the confirmed-pending feed permission/capture.
