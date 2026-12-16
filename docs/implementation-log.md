# Implementation log

## 12 December 2026 — Frontend CI and hosted qualification handoff (ADR-72)

Reproduce npm's 43-test partial selection; include all four frontend files and add an
independent Node 24 CI job. Verify the official setup-node v7 tag before pinning it.
A sandboxed GitHub authentication failure is a sandbox artifact: read-only access outside
it works. Inspect job metadata only: current public main fails lint and passes the old
installed-distribution workflow; neither run qualifies the pending ADR-67–72 code.
Prepare an isolated local branch and review packet, preserving the main checkout/index
and historical evidence. No public publication, provider authentication, operator setup,
paper session or source-policy change. Exact checks follow in the dated qualification.

## 12 December 2026 — Root lint/format baseline (ADR-71)

Checkpoint dirty ADR-67–70 work and prior delivery. Reproduce 1,703 findings and 87
unformatted files. Keep all selected rules and 100 columns; apply import/format fixes and
AST-checked source wrapping rather than adding exclusions/suppressions. Preserve original
unused imported bindings. Review each non-format warning and narrow broad test exceptions
to actual types. An initially guessed KeyError fails two tests because the registry wraps
it as ValueError; correct expectations and rerun. A test-alias collision/incorrect unused
binding and four docstring trailing-space differences are caught during static/structural
qualification and corrected before the full-suite freeze. Initial probe collection lacks
its standalone import path; repeat separately with the proper path and dotenv disabled.
All 172 normalized Python shapes then match, and root lint/format pass. Freeze source
before full/runtime/install qualification; dated evidence records exact final results.
No financial/policy/authority changes, retained artifact regeneration, credential use,
provider requests, operator provisioning or actual paper session.


**Post-export hygiene correction.** The first final gate blocks a newly arrived untracked
`key.txt` (absent at checkpoint) and the wrapped known-fake console fixture. Delete the
blocked generated ZIP without printing key values. Keep the operator file in place, set
0600 permissions and add only `/key.txt` to `.gitignore`; this is credential protection,
not a Ruff/source-code exemption. Extend the existing scanner exception only for the exact
new line shape of the already reviewed fake fixture, retaining its exact path/rule/value
constraints and historical shape. Actual Gitleaks accepts that fake line and rejects both
a one-character variant at the same path and the same line at another path. All **18**
scanner regressions pass on each boundary interpreter after this config change. No Python
source changes follow the full suite; no full rerun after the config-only correction is
claimed. The wheel/sdist contain neither scanner config nor ignore policy and are unchanged.
Keep the blocked redacted report/metadata; deliver only the regenerated, rescanned ZIP.
Credential rotation remains unverified. The original operator key is never displayed,
authenticated, copied into the replacement bundle or rotated by the agent.

## 12 December 2026 — Wider blocking type gate (ADR-70)

Preserve dirty ADR-67/68/69 work, both staged checker deletions and all retained evidence.
The 84-file exploratory scope yields 54 errors, including followed governance modules;
explicitly include governance for 91 selected files. Use a checkout-only mypy configuration
with unannotated-body and missing-import checks and no blanket error suppression. Correct
container/optional-state inference, JSON envelope TypedDicts, broker-status annotations,
local-name reuse and narrow casts whose facts already follow from runtime checks. Keep
arithmetic, journal keys/policy versions, approvals and ownership enforcement intact.
An initial Fill import points to the wrong module; the missing-import gate catches it;
use the existing order_request module. Fix scoped import ordering/formatting and recheck.
The first full suite rejects duplicate private journal TypedDict class names; give the
account/execution types distinct names and repeat qualification without changing fields.
A changed-module lint comparison catches one new overlong cast line; wrap it with identical
AST, retain that proof and rebuild installed distributions. The final comparison retains
the same 76 pre-existing E501/one UP035 findings and removes two import-order findings.
Actual-checker copies prove clean input and reject a bad quantity in all five families.
Independent blocking CI spans supported minors; local full/install/runtime-shape evidence
is recorded separately. Static typing does not qualify actual paper operations.

## 12 December 2026 — Canonical architecture enforcement (ADR-69)

Checkpoint the preceding dirty ADR-67/68 work and cumulative delivery. Measure current
lint debt (1,705 findings, 87 unformatted files), then close the next bounded independent
mechanical item: one import checker. An initial suspicion about the default root is
incorrect; reproduce its correct behavior. The confirmed defect is nonexistent-root
exit 0 / PASSED. Six new regression cases fail before implementation. Centralize the
combined check in one API, use one CLI, remove both wrappers with `git rm`, and migrate
active tests/docs. Compare all three old commands reconstructed from HEAD/checkpoint
hashes with the new command on clean/forbidden/cyclic fixtures. Keep rule definitions
and graph algorithm unchanged; installed probes expose parent-path exclusion and empty
eligible-scope defects, repaired after four failing regressions. Add an independent stdlib-only CI gate. Focused boundary
and poison checks pass on both supported boundary interpreters; full/install/export
qualification follows in the dated record. No operator or trading policy change.

## 12 December 2026 — Secret and export hygiene (ADR-68)

Preserve the preceding dirty dependency/storage work. Initial default scans flag 59
findings in each of working source and history: reviewed SHA digests, deterministic
console IDs and fake-key regressions. Add narrowly scoped path-plus-complete-line
exceptions rather than suppressing files/rules. A provider-rule test exposes newline
consumption across empty environment assignments; restrict assignment whitespace to
horizontal space. Prove new secrets still block, including historical deletion and
export poisoning. Pin official scanner archives/binaries, redact reports, refuse tool
errors and shallow history, and add separate security/distribution gates. Preserve all
application/UI/evidence bytes. Exact qualification follows in the dated report; actual
credential rotation and feed/operator qualification remain open.

## 12 December 2026 — Reproducible dependency installation (ADR-67)

Proceed with the next independent mechanical item after feed/operator discovery: supported
CPython 3.12–3.14, existing runtime/dev and build versions pinned, three universal hashed
profiles, offline input/lock drift checking and deliberate pinned-compiler regeneration.
Use isolated temporary environments; never synchronize the project venv. Build from sdist
with locked tools and install runtime hashes before a no-dependency local wheel install.
Extend installed-artifact checks to Python metadata and exact runtime closure; add separate
full-test/distribution CI matrices across all declared minors. Preserve UI, financial policy and historical evidence; the one shared-writer change is
explicitly qualified. Initial focused lint catches an unused import;
format the added packaging assertion. Exact local results follow in the dated record.
The first min/max full suites expose one real 3.12 failure: large-journal JSON encoding
uses 26,488,602 transient bytes against the unchanged 8 MiB regression. Change the shared
atomic writer to consume encoder chunks incrementally, preserving exact bytes and atomic
replacement/cleanup. Repeat both full suites and rebuilt installed artifacts; initial 3.14
success alone is insufficient for the final source. Actual feed/operator qualification
and the broader audit remain open.

## 11 December 2026 — Feed discovery and supervised operator rehearsal (ADR-66)

Locate known project recordings instead of asking the owner to supply unknown paths.
Add a bounded offline diagnostic and concrete review packet. Discover event-only captures,
a small UNKNOWN-session recording without source book clocks and an ambiguous appended
legacy probe. Keep no-execution/source-qualification flags false, do not provision roots or
infer approvals, and retain already confirmed Mac/internal broker/INR 10,000 choices.

The full captured ORB policy now has a combined strict-supervision/operating/account rehearsal
in TEST-ONLY roots. Three cases cover adverse partial entries with shrinking ceilings,
target-flat, partial-stop/nonflat, operator STOP and separate-process read-only inspection.
Initial failures are fixture-only: sizing stress omitted from sensitivity scenarios, and
an incorrect action-count expectation in the STOP branch. Correct those without changing
runtime code. Readiness negative cases retain tamper, order, raw-summary, size/symlink,
read-only and exclusive-output refusal. Exact final commands/counts/preservation follow in
the dated qualification record. Actual source/operator and economic qualification remain open.

## 11 December 2026 — Governed ORB-15 caps and stop/target execution (ADR-65)

Compose explicit actual-entry ceilings and captured-book bracket exits with the existing
governed path. Keep the feature/candidate adapter stateless; generic per-book terms can
only reduce an accepted entry. Check cumulative fees, adverse tick rounding, reserve,
exposure and stressed-stop feasibility before booking. Derive brackets from actual weighted
entries and freeze the first ordered stop/target trigger. Cancel BUY remainders, run exits
through existing risk/sizing and permit fills only on later eligible books.

Fresh-process regressions expose a new Decimal serialization omission in the cap verifier;
compare canonical journal encodings before hashing. A final negative source/venue regression
then fails twice; enforce the plan identity for entry books and ignore foreign triggers, and
repeat the passing pre-fix full suite after the change. Other initial failures are fixture
cost-field/thread-access corrections. Tests retain STOP, duplicate/regressing-book refusal,
partial/missing exits, gap losses, time/data gates and immutable read-only recovery. Final
commands, counts and preservation are in the dated qualification record. No actual paper
session, approved-settings substitution or historical artifact rewrite occurs.

## 10 December 2026 — Captured ORB-15 signal binding (ADR-64)

Add a typed finalized as-traded minute and allowlisted feed-journal reconstruction. The
new captured policy uses the existing screen with frozen per-minute availability, including
local processing deadlines. Ordinary quote OHLC fields are ineligible. Bind explicit source,
venue, signal age, capital and actual schedule contents to the signed intraday path and
concrete stateless candidate adapter. Retain ordinary risk/sizing/STOP, suppress repeated
entry, and replay features/candidates from the captured prefix in a fresh process.

Thirty-seven synthetic cases cover source semantics, revisions and deadline poisoning,
expired/no signals, fee-content substitution, candidate substitution, risk veto/STOP, partial
fills, daily flatness and read-only semantic recovery. Full commands/results and preservation
are in the dated qualification record. This closes only signal binding: governed actual-
entry scenario sizing/brackets, actual source/operator/operating and economic evidence
remain open. No activation, financial defaults, UI or historical report changes.

## 10 December 2026 — Governed intraday closeout (ADR-63)

Prioritize the paper path over further mechanical work. Initial regression collection fails
because the schedule module is absent. Implement an explicit signed intraday session schedule
through existing governed composition, risk/sizing, durable execution and settlement. Add
cutoff cancellation, physical per-order admission/fill checks, automatic liquidation
candidates and independent daily flat observation. Preserve STOP, risk/rate vetoes and
remaining positions. No invented exit, changed financial default or source-time promotion.

Boundary tests reproduce direct fresh-session adoption with an unprotected logical clock;
require the concrete dispatcher capability. Strict supervised integration reproduces the
account receipt vocabulary gap; add only the two policy-verified safety actions. Separate
fixture corrections handle synthetic heartbeat jumps, pytest fixture aliasing and retained
minimum selection for rechained semantic tests. New module: 27 cases, including actual
supervised operating limits, account inspection and separate-process read-only recovery.
Exact final suite, preservation and packaging evidence is in the dated qualification record.

## 10 December 2026 — Installed application distribution (ADR-62 / F11)

Resume from ADR-61 with permitted history/book-time evidence still pending. Preserve the
dirty composition/evaluation work and local artifacts. Reproduce the mechanical packaging
defect before changing configuration: all five installed-artifact tests fail. The old wheel
omits 80 existing application Python files and all eight frontend assets.

Discover application subpackages within explicit allowed families, add a frontend package
marker and public-asset package data, and bound source-distribution contents. Build a wheel
from the sdist and install into separate temporary environments. Verify module origins,
console entry point and real loopback/read-only HTTP responses outside the checkout with
isolated Python. Add a dedicated distribution CI lane on 3.12/3.14; hosted execution remains
unobserved. Preserve original frontend source bytes, fees/authority and runtime declarations.
See [distribution](distribution.md) and its dated qualification record for exact checks.

## 10 December 2026 — Paired ORB-15 comparison facility (ADR-61)

Resume the existing dirty checkout and preserve the preceding uncommitted composition work.
Add cash and first-post-range-close baselines, a deterministic paired report and structural
input checks through the existing replay validators. Both public paths retain net fees,
risk vetoes, failed exits and missing-journal refusal. No strict-comparator exception or
synthetic-default session setup. Index quote arrivals to avoid repeated full scans.

Initial 14 contract cases fail because the comparison module is absent. File-entry tests
then expose three implementation defects: an empty ledger escapes failure reporting and
boolean bar/depth prices are silently converted to numbers. Fix these; separately correct
a test's nonexistent artifact-reader import. Later-signal coverage and changed-input guards
prevent misleading paired scores. Final new module: 29 cases. Full verification and exact
counts are in the dated qualification record. The owner reconfirms actual history/book-time
evidence is pending. No provider/account API, credentials, original UI/artifact regeneration,
actual economic result, paper session, AI/MCP connection or agent git commit/push.

## 6 December 2026 — ORB-15 offline research composition (ADR-60)

Continue from externally committed clean HEAD `1b00b9c`; no agent commit/push. Eighteen
initial contract tests fail because the composition module is absent. Add explicit ORB
specification and a candidate-only research callable that reuses the existing screen.
Extend the existing replay with source decision clocks, independent prefix validation,
actual-entry range-low geometry and cumulative fee-inclusive scenario/cash/exposure caps.
A regression exposes unused entry quantities adding shares at a cheaper later price;
retain a total share ceiling that can only shrink. Keep risk-policy rejection rather than
change real policy; the happy fixture explicitly supplies a compatible synthetic policy.
Correct an UNKNOWN-availability fixture to have no asserted availability, preserving the
canonical constructor's refusal. Record gap losses truthfully beyond the modelled budget.

Earlier intraday run/config payloads and pipeline configuration identity are verified
against their old form, including the dataclass type marker. Actual-feed denial, original
frontend/artifacts, earlier reports, risk defaults and fee schedules remain unchanged.
No provider/account API, credentials, actual session activation or AI/MCP connection.
Exact checks and source hashes: dated qualification report and remediation progress.

## 6 December 2026 — Offline intraday execution in existing harnesses (ADR-59)

Resume the recorded next step without replacing the frontend. Add explicit intraday policy
and canonical-book replay to both public run paths. Test later-price repricing, stop/target
gaps, entry refusal, limited/replayed liquidity, partial fees and missed daily square-off.
Pipeline fills reuse risk/sizing; forced exits bypass no veto. Fix legacy config identity
and broker-call compatibility caught by integration regressions. A further regression
catches marks aging from receipt rather than book time; correct the age basis. A last-share fee-budget regression also catches zero-quantity
accrual; refuse that fill without spending cash or liquidity. New versions
identify intraday behavior; no historical journal migration or default policy activation.

Update the read-only observer's blocker wording to actual-feed composition, still blocked.
No provider/account API, credentials, actual operator grant, trade or git commit/push.
Exact counts, source hashes and preservation evidence: dated qualification record and
remediation progress. Next is ORB-15 strategy/stop composition on qualified permitted data;
actual paper and AI/MCP remain unconnected.

## 5 December 2026 — Session-extension decoder and audit completion matrix (ADR-58)

Owner authorizes the next paper-harness work and asks whether the audit plan is complete.
It is not: add a dated phase matrix without rewriting the original November findings.
Extend the existing decoder/feed path to retain auction/pre-open status/time and auction
quote fields, validate wire types, reject duplicate-field erasure and reset segment state
on connection changes. Keep the lifetime denial fence and original UI/risk/fee behavior.
Actual private-capture remapping yields ten UNKNOWN quotes with zero unknown fields;
this is decoding evidence, not execution or economic qualification. Initial regressions
reproduce 28 failures plus three later duplicate erasures; the final verification report
records passing checks and the corrected single-LTPC fixture. No agent commit/push or
market/account API. Next remains intraday entry/exit/daily square-off in the existing harness.
See `upstox-session-extensions.md`, `audit-reconciliation-and-plan.md` and dated progress.

## 2026-12-04 — Actual provider observations in the original frontend (ADR-57)

The owner authorizes checking existing providers and requests the original frontend with
actual data. Upstox quote/status GETs and a bounded V3 capture work; Groww auth returns 403.
Initially a separate live page was added and opened; the owner correctly rejects that UI
choice. Remove it and integrate actual observations into the existing Command Centre,
role tiles, workflow ring, navigation and backend. Preserve the original entry HTML,
stylesheet and all 66 original local artifact files; recorded histories remain available
with synthetic labels. Reconnect the server to the existing artifact root. No AI loop,
orders or portfolio are fabricated. The actual market has closed before final inspection.

The real capture also exposes old mapper classification of NORMAL_OPEN plus undecoded CAS
as REGULAR. Three regressions fail, then pass after a versioned unknown-session latch;
extension-only packets fence immediately and later segment-only packets cannot restore
regular permission. Real capture replay: ten UNKNOWN quotes. Full qualified CAS support
and intraday execution remain open. Starting HEAD 749edd5 advances externally to b310e8e
during this task; no agent git commit/push is performed. Exact checks: remediation progress
and `qualification/2026-12-04-live-market-observation/`.

## 2026-12-04 — ₹10,000 intraday research feasibility (ADR-56)

Starting HEAD `749edd578f98a769a086ab1e832395432c4e80c7`; preserve all prior dirty work.
Record the owner's Mac/internal-broker/₹10,000/intraday choices separately from unapproved
numeric proposals. Add one ORB-15 research-only signal/cost screen using canonical data,
the existing point-in-time ledger and unchanged shared intraday cost model. Freeze each
minute by its own close/lag; block required missing/late/invalid bars and calculate only
hypothetical reference-price quantity and slippage scenarios. Add immutable local reports,
input/source hashes, a concrete study protocol and host observations. No active strategy,
execution contract, account/authority or private roots are created or modified.

Thirty-nine new cases pass. Full checks and synthetic evidence: `remediation-progress.md`
and `qualification/2026-12-04-intraday-research/`. The existing execution harness still
refuses unmodelled intraday square-off. Next is a bounded extension through that run path,
then evaluation on permitted history. Provider permission/capture remain confirmed pending.
No profitability, paper readiness, provider operation or release is claimed.

## 2026-12-04 — Operator first-start preflight and signed operating bounds (ADR-55)

Baseline `749edd578f98a769a086ab1e832395432c4e80c7`; preserve 14 starting untracked inputs.
Add read-only fresh account/ledger/current-authority preflight, nonblocking writer refusal,
exclusive advisory reports and an explicit operator planning worksheet. Sign opt-in v3
session duration/action/cancellation/storage/monitor bounds and local root identity pins.
Repeat fresh checks on owner before claims; failed bootstrap cannot claim later. Enforce
OS time on owner/watchdog and across slow permission work, refuse excess action admission,
preserve post-commit possible outcomes and distinguish late cancellation. Retain/check budget
receipts. Extract/bind the clock source without changing financial policy or historic records.

New synthetic module passes 38 cases; the standalone first-start/partial-fill/duplicate/STOP/
close/fresh-Python inspection passes with 0.111 seconds request-to-cancellation and unchanged
finances. Configured final checks and diagnostics: `remediation-progress.md`; operating
contract: `paper-operator-preflight.md`. Phase 3 remains PARTIALLY COMPLETE. The owner confirms
Upstox use permission and active-market capture are both pending. Actual operator/host trust,
independent retention and coherent rollback remain open. No provider, real account, credential,
deployment, commit/push or external message is operated. Stop before actual qualification.

## 2026-12-03 — Bounded synthetic paper capacity and STOP qualification (ADR-54)

Baseline `4d3caf73e0ade94fafed3b1e4a75da3afe811676` plus prior dirty remediation. A bounded
12-cycle profile reproduced peak-memory and STOP-latency failures. Reuse only identical
validated settlement checkpoints, then batch existing owner safety cancellations within
one durable broker INTENT/EFFECT and reconcile. Interrupted cancellation stays uncertain;
complete reconstruction preserves fills/fees/cash. Sign new broker policy/source binding;
retain historical artifacts. No limits, financial assumptions or serializer were changed.

Add an explicit-bounds development tool and retained failed/final synthetic reports. Same
normal bounds now pass: 60 actions in 27.846 seconds, STOP fence 0.090 s, cancellation
1.045 s, peak-RSS growth 73,203,712 bytes. Monitor and actual risk-cap exhaustion preserve
finances and refuse incomplete-account inspection/reopening. Exact test/static results:
`remediation-progress.md`; contract/evidence: `paper-capacity-qualification.md`.

Phase 3 remains PARTIALLY COMPLETE. Next is the operator-bound first-session preflight and
actual feed permission/active-session qualification. No real account/provider, deployment,
commit/push, used-session restart or paid-service release is performed. This bounded batch
ends before that operating qualification.

## 2026-12-03 — Phase 3 deny-only runtime supervision (ADR-53)

Baseline `4d3caf73e0ade94fafed3b1e4a75da3afe811676`; preserve the existing progress edit,
account-binding doc, decision-trace tests and historical review inputs. Add a stdlib-only
separate monitor with signed v3 root/source/bounds/capacity binding, single-use inherited
channel and exact challenge/sequence checks. Direct fresh composition cannot omit its
bound capability. Active deadlines survive watchdog traffic; timeout/death/replay/unsafe
storage deny and never reset accounts or borrow leases. Retain start/terminal observations
and validate recorded CHECK acknowledgments during read-only reconstruction. Post-commit
failures preserve possible outcomes. A test-harness shared-lock/SIGSTOP race is bounded
without claiming a pending STOP was committed or relaxing owner deadlines.

All qualification uses disposable synthetic processes/accounts and TEST-ONLY keys; no real
provider, credential, operator session, release or deployment is operated. Exact passing
counts and checks are recorded in `remediation-progress.md`. Phase 3 remains PARTIALLY
COMPLETE; trusted deployment/independent retention, rollback/recovery, capacity and provider
qualification remain open. Next: bounded synthetic capacity/STOP-latency soak.

## 2026-12-03 — Phase 3 OS-clock fencing and independent process fault matrix

Effective implementation baseline: `90ba1c4a737a1db000f1b5cabe0954263906b927`; prior untracked
account modules/docs/tests, decision-trace tests and historical review inputs are preserved.
ADR-52 fixes reproduced owner deadline, final evidence acknowledgment and idle-heartbeat gaps
when injected clocks freeze. Sign actual dispatch v2 with stdlib OS monotonic identity and
source. Include initial clock reads, permission/market checks, receipt work and post-commit
acknowledgment in the owner's existing action budget. Track OS watchdog action/heartbeat
age and probe duration. Validate three canonical OS samples within/across each durable
physical dispatch receipt. Do not rewrite or upgrade old artifacts or choose operating limits.

Independent disposable child-process tests pause at strategy/control/account/broker/cost/
effect boundaries. Parent confirms stopped state, holds no execution lease, verifies both
locks and frozen histories, then commits TEST-ONLY signed STOP, resumes, or kills only that
child. Preserve effects and incomplete receipts; blocked STOP is not a committed denial and
process death is not cancellation confirmation. Complete lower accounting reconstructs;
open broker intents and account closure omissions remain unqualified and non-executable.

Forty new supervision cases include explicit possible-outcome flags for post-commit
fence/expiry/clock denials. Exact full-suite/static checks and delta are in `remediation-progress.md`; API/evidence and v2
provisioning changes are in `paper-process-supervision.md`. Phase 3 remains PARTIALLY COMPLETE.
No production supervisor, real account/session, provider, credential, fee/financial policy,
deployment, release or used-session restart was introduced.

## 2026-12-03 — Phase 3 operator account/root binding and retained receipts

Starting HEAD: `2161a269987fea06931a9bc28b94683d35b72aa2`. Prior feature/risk/dispatch runtime
work is now committed; preserve the existing untracked review inputs and decision-trace test
module. ADR-51 adds a concrete signed account policy, immutable operator-signed root/session
mapping and one account/currency registry slot independent of session/key/directory. The
owner holds the account lock before ledger/control locks. Persist START before ledger
acquisition, initial heads, per-action external INTENT/EFFECT receipts and final CLOSE.
Runtime holds no signing key. Direct strict fresh composition requires its account capability.

Require retained account minima and refuse used claims, second roots/writers, rollback,
unsafe files, replaced storage, write failures and capacity exhaustion without pruning.
Independently reconstruct all four local histories and complete captured-feature decisions,
comparing each external prefix/action/final suffix. Inspection is read-only and never reopens
execution. Account failures preserve incomplete evidence and owner safety cancellation via
usable lower accounting. No-op heartbeats conserve external and local receipts.

Synthetic regressions include partial fills/duplicate liquidity, STOP, independent writer
exclusion, fresh Python inspection and SIGKILL after local decision effects but before the
external effect. Exact verification/delivery: `remediation-progress.md`; API and limits:
`paper-account-binding.md`. Phase 3 remains PARTIALLY COMPLETE. Trusted provisioning/receipt
retention, coherent rollback of all trusted roots, external supervision, operational capacity
and real provider/history qualification remain open. No financial/fee policy, historical
result, real account, provider connection, credential or release operation changed.

## 2026-12-03 — Phase 3 captured-observation features and complete decision traces

HEAD remains `3340be0`; all prior dirty/untracked work and historical inputs are preserved.
ADR-50 adds signed CapturedFeaturePolicy and an owner-internal decision entry point. Build
context/momentum snapshots from accepted canonical observations in the checked feed prefix,
with explicit availability/staleness/history bounds and exact input/observation references.
Do not derive bars from quote/candle caches. Strict sessions refuse caller snapshots and
factories; legacy compatibility sessions cannot claim captured-feature provenance.

Record complete candidate output, risk contexts/checks/verdicts, signed approval cap, sizing
inputs/results and submission/no-trade outcomes inside the existing durable action pair.
Independently reconstruct features/strategy/risk/sizing from verified prefixes and compare
original request bindings, preserving vetoes and duplicate-not-resent semantics. Startup
reconciliation now accepts actual dispatch/feature policies; no verdict permits reopening.

Fifty new synthetic cases cover revisions, availability, ambiguity, multiple candidates and
intervening reservations, veto/no-trade/empty output, momentum, partial fills, semantic
tampering, failures/capacity, fresh Python inspection and SIGKILL. Exact configured checks
and cumulative delta are recorded in remediation progress. API/limits:
`paper-decision-provenance.md`.

Phase 3 remains PARTIALLY COMPLETE. Source-specific provider normalization/finalization,
actual history qualification, account/root mapping, coherent rollback and external operating
supervision remain open. Used-session reopening stays blocked. No financial/fee policy,
historical result, provider connection or real operator-session state was changed.

## 2026-12-03 — Phase 3 durable observed risk memory and physical dispatch receipts

HEAD remains `3340be0`; all prior dirty/untracked work and historical inputs are preserved.
ADR-49 signs the actual dispatcher policy/source bindings and adds bounded owner-written
action pairs, observed valuations, rate/universe updates and physical gate/window receipts.
Persist intent before action/factory work and effect before acknowledgment. Failed risk
evidence fences admission while leaving safety cancellation available through intact accounting.

Read-only inspection holds ledger/control locks, reconstructs fresh accounting/feed objects
and independently replays prefixes to derive marks, equity, peak/latch and rolling rates.
Verify historical signed windows, physical action deadlines, external four-head minima and
complete suffix coverage. Return immutable evidence without a lease or execution permission.
No-op polls conserve all four journals; capacity exhaustion never prunes prior evidence.

Forty-two new synthetic cases include a new inspector process, SIGKILL after effects/before
risk commit, semantic tampering, unsafe files, disk failure and retained used-root refusal.
The configured suite passes 1,997 tests plus 115 subtests. Exact checks/delta are recorded
in remediation progress; design/API/provisioning change is in `paper-risk-memory.md`.

Phase 3 remains PARTIALLY COMPLETE. Full feature/source/decision provenance, trusted clock
provisioning, coherent rollback, external supervision and operating qualification remain open.
Used-session reopening stays blocked. No financial/fee policy or historical result changed.

## 2026-12-03 — Phase 3 bounded clock dispatcher and independent STOP heartbeat

HEAD remains `3340be0`; all earlier dirty/untracked work and historical inputs are preserved.
ADR-48 adds PaperDispatcher with one dedicated lease-owning writer, capacity-one queue,
independent read-only control/time watchdog and sticky fencing. Preserve thread/fork lease
checks; do not lend the caller's acquired lease to worker threads. Read actual controls/
clock again after slow checks, after durable intents and before fill booking. Revalidate
actual-time feed eligibility and support features built for the owner's exact logical sample.
Use independent authority clock views with identical signed roots/receipts/configuration.

Heartbeat checks TTL without market events and avoids durable no-op writes. Fence late or
stalled work; retain separate cancellation confirmation/error. Only the owner cancels;
uncertain histories remain poisoned/inspect-only. Close cannot steal a stalled owner's lease.
Thirty-one synthetic acceptance tests and full configured checks are recorded in remediation
progress. Design/physical-time limits: `paper-dispatcher.md`.

Phase 3 remains PARTIALLY COMPLETE. Trusted clock/timing bootstrap, complete durable risk/
actual-time/decision provenance, full feature composition, external stall supervision and
operating qualification remain open. Used-session reopening stays blocked. No numeric/fee
policy, real operator session, provider connection, historical result or import rule changed.

## 2026-12-02 — Phase 3 fresh governed paper composition

HEAD remains `3340be0`; earlier dirty/untracked work and historical inputs are preserved.
ADR-47 adds opt-in FreshPaperSession over actual bound components and an unused acquired
lease. Call the strategy internally, derive current signed universe/ledger/feed inputs,
evaluate risk then sizing, and submit through existing durable settlement. Recheck current
configuration/authority around strategy execution, for each order, after sizing and before
captured-quote execution. Record the signed operator quantity cap in risk checks. Preserve
pending reservations, drawdown latch and rolling submission-rate inputs without caller resets.

Keep cancellation/reconciliation after denial, reject concurrent actions and latch wrapper
failure. Used sessions cannot reopen with empty risk memory. Actual composed histories pass
fresh read-only reconstruction. Forty-six new synthetic contracts cover these boundaries;
full commands/counts/delta are in remediation progress. See `fresh-paper-session.md`.

Phase 3 remains PARTIALLY COMPLETE. This uses the existing stable sampled UTC clock contract;
a wall-clock dispatcher, independent STOP heartbeat, trusted bootstrap, durable complete risk/
decision provenance, full feature composition and operational qualification remain open.
No numeric/fee policy, real operator session or provider connection changed.

## 2026-12-02 — Phase 3 actual configuration and current-authority startup reconciliation

HEAD remains `3340be0`; prior dirty/untracked work and historical inputs are preserved.
ADR-46 derives signed role hashes from actual strategy/risk/sizing/data configuration and
bounded local source artifacts. Bind actual mapper settings and risk-rule identity. Hold
ledger and current control locks across fresh joint recovery; check current STOP/revocation,
expiry, unchanged configuration, healthy feed, replay-backed marks, halts and pending scope/
risk limits. Return immutable reconciliation metadata with no write, lease or reopening.

Forty new synthetic tests include two fresh inspectors and a subsequent STOP inspector,
both-lock probes, changing configurations, expiry/clock boundaries, unsafe sources and all
real mapper constructor settings. Full counts/commands and cumulative delta are recorded in
`remediation-progress.md`; design/trust limits are in `paper-startup-reconciliation.md`.
Source fingerprints are local artifact identifiers, not runtime or OS attestation.

Phase 3 remains PARTIALLY COMPLETE. Next compose a fresh session with per-action bound
configuration/current-authority/risk/sizing checks; keep used-session reopening blocked.
Trusted provisioning, complete RiskContext, scheduling and operational qualification remain
open. No numeric/fee policy, provider connection or actual operator session was changed.

## 2026-12-02 — Phase 3 durable feed-state and consumed-event reconstruction

HEAD remains `3340be0`; prior dirty/untracked support and historical artifacts are preserved.
ADR-45 adds opt-in `PaperFeedCoordinator`, typed bounded fsynced feed INTENT/EFFECT evidence
and fresh joint feed/accounting inspection. Preserve quality identity/revision decisions,
transport sticky failures, per-instrument quote coverage and exact raw-frame bindings.
Keep quote receipt age, book age, bar health and signed authority distinct. Compare exact
broker tick/time/fill history against feed admissions and retain broker replay guards.

Refuse incomplete intents, changed mappings/configurations, corrupt/foreign/regressed
history and outside TICKs. A rehashed-result regression exposed Python `false == 0`
comparison; canonical typed hashes now reject it. Failed writes/fsync/capacity poison feed
processing. Return copied diagnostics plus recovered accounting, with no reset, lease,
halt clearance or reopening. Five SIGKILL boundaries each use two fresh inspector processes.

Final command/count/timing and cumulative delta evidence are in `remediation-progress.md`.
Phase 3 remains PARTIALLY COMPLETE. Actual artifact-to-authority config derivation and a
current-authority startup/reconciliation gate are next; trusted provisioning, scheduling,
operational capacity and complete runner qualification remain open. No numeric/fee policy,
historic result, provider connection or actual operator session was changed.

## 2026-12-02 — Phase 3 pending paper reservation reconstruction

HEAD remains `3340be0`; prior dirty/untracked work and historical artifacts are preserved.
ADR-44 adds frozen pending-risk queries to live and recovered joint settlement views.
Derive original-request remainders from reconciled lifecycle/broker evidence. Pending BUYs
reserve whole-book cash/exposure; SELLs encumber settled shares and release no exposure
or cash until booked. Require explicit fresh Decimal marks and refuse uncertain quantities,
cash shortfalls or over-encumbered shares. Retain heads, approval bindings and halts.
Add no mutable reservation store, checkpoint write, approval or reopening capability.

Verified **1,795 pytest + 115 subtests**, **488 remediation**, **75 focused (31 new
reservation + 44 settlement cases)**, **43 frontend**, **0 import violations**, narrow
mypy **45 files**, scoped mypy **2 changed runtime modules**. Six SIGKILL boundaries now
check pending quantities/notional in two fresh inspectors each. Four changed runtime/test
files lint/format clean; global debt remains 1,723 Ruff findings / 85 format failures.
Exact commands, timings and cumulative delta are in `remediation-progress.md`.

Phase 3 remains PARTIALLY COMPLETE. Feed-state/event recovery is next; current-authority
reopening, actual config derivation, trusted provisioning and operational qualification
remain open. No numeric/fee policy, historic result or operator session was changed.

## 2026-12-02 — Phase 3 joint lifecycle/portfolio reconstruction

HEAD remains `3340be0`; preserved earlier untracked runtime support and historical work.
Added opt-in `PaperSettlementCoordinator` (ADR-43): approval/key intent precedes broker
submission, with strict fsynced combined lifecycle/portfolio snapshots linked to broker
heads. Preserve consumed approvals and exact fill economics. Failed operations/checkpoints
poison execution; construction never repairs/adopts used evidence.

Offline inspection verifies both histories/receipts and original sizing requests under one
guard, restores fresh instances, replays missing broker evidence and settles once in actual
execution chronology. Standard order-grouped broker queries stay unchanged. Compare exact
financial/order state, preserve halts and return read queries without resetting ownership.

Verified **1,764 pytest + 115 subtests**, **457 remediation**, **156 focused (44 new
settlement cases)**, **43 frontend**, zero import violations, narrow mypy **45 files** and
scoped mypy **2 changed runtime modules**. Six real SIGKILL boundaries each reconstruct
twice in fresh processes. Storage faults, approval reuse and semantic/financial mismatches
fail closed. Three changed runtime/test files lint/format clean; global debt remains 1,723
findings / 85 format failures. An initial forbidden hash-helper import was removed without
changing architecture rules. Exact evidence and delta: `remediation-progress.md`.

Phase 3 remains PARTIALLY COMPLETE. Next recover feed-quality/consumed-event identities and
pending exposure before designing an explicit current-authority reopening gate. Stop on
duplicate effects, replenished quote liquidity, lost pending-buy reservations or new risk
admitted with incomplete recovery/current STOP. No commit/push, provider/credential action,
deployment, actual operator session or release was performed.

## 2026-12-02 — Phase 3 durable paper actions and offline reconstruction

HEAD stays `3340be0`; preserved all previous authority/ownership/F13 and historical work.
Added opt-in `DurablePaperBroker` with a separately signed config identity (ADR-42).
Fsync exact intent before each outer broker mutation and effect before success. Preserve
order/fill admission receipts, exact money and pre/post state, including quote-consumption
guards, acceptance clocks and cumulative fees. Nested actions share one intent. Failures
poison execution; uncertain errors never assert no order exists. Explicit initialization
requires fresh unused ownership evidence; construction cannot repair/adopt used journals.

Offline inspection excludes live owners, verifies bounded history against an external
head, rejects unmatched intents and replays into a newly constructed engine. Compare every
result/state/admission set and verify ledger accounting from fills. Return read queries;
keep the restart gate blocked. Raw/in-memory components and numeric policies are unchanged.

Verified **1,720 pytest + 115 subtests**, **413 remediation tests**, **112 focused cases
(39 new journal tests)**, **43 frontend tests**, zero import violations, narrow mypy
**45 files** and scoped mypy **5 runtime files**. Actual process death at four write/action
boundaries and separate fresh-process inspection pass. Five changed runtime/test files
lint/format clean; global debt remains 1,723 findings and 85 format failures. Initial missing
component collection and one recovery-view metadata failure were fixed before final runs.
Exact commands, limits and cumulative delta delivery: `remediation-progress.md`.

Phase 3 remains PARTIALLY COMPLETE. Next recover lifecycle/approvals and portfolio/settlement
against durable reports, including a crash between fill and booking; reconcile feed and
pending risk before reopening. Stop on duplicate effects/reused approvals or new risk with
incomplete recovery. No commit/push, provider/credential, deployment or real session action.

## 2026-12-01 — Phase 3 exclusive paper ownership and restart barrier

Started at unchanged HEAD `3340be0`; preserved prior authority/F13 work and historical
inputs. Reproduced two brokers submitting under one valid grant and an empty fresh broker
submitting after another instance's partial fill. Added `PaperSessionLease` (ADR-41): one
lifetime exclusive lock per configured canonical ledger root, bound to one broker/process/
execution thread. Missing, released, inherited or mismatched ownership denies actions.
Fork-child close preserves the parent's lock; foreign threads cannot act or close it.

Durably mark OPEN on acquisition and DIRTY before possible mutation. Atomic replacement
requires directory fsync; failures poison ownership before execution. Used orderly close
and process death require recovery; only unused orderly close restores FRESH. No reset or
financial recovery API is provided. Governed policy v2 binds the ownership policy into
config identity; old v1 grants do not silently authorize v2. Raw simulators and numeric
policies stay unchanged. The configured root remains an operator trust responsibility.

Verified **1,681 pytest + 115 subtests**, **374 remediation tests**, **73 focused tests
(28 new ownership cases)**, **43 frontend tests**, zero import violations, narrow mypy
**45 files** and scoped mypy **3 runtime files**. Actual subprocess death/concurrency,
fork, thread and storage-failure tests pass. Four changed runtime/test files lint/format
clean; global debt remains 1,723 Ruff findings and 85 format failures. Exact checks and
delivery baseline: `remediation-progress.md`.

Phase 3 remains PARTIALLY COMPLETE. Next experiment is durable execution-intent/effect
journals and fresh-process broker/portfolio/feed reconstruction before reconciliation can
permit reopening. Stop on duplicated financial effects or new risk admitted with missing/
corrupt recovery evidence. No commit/push, provider/credential operation, deployment or
actual operator session was performed.

## 2026-12-01 — Phase 3 F01/F16 signed paper authority component

Started at `3340be0`; preserved prior untracked F13 support, F04/F13 tests, cost docs and
historical review inputs. Added an explicit governed paper adapter with signed operator
controls (ADR-40). Grants bind session, private INR paper mode, instruments, quantity cap,
config hashes and validity. Recheck current signed controls at each order/retry/tick;
stop/revocation/expiry cancels resting remainders while original fills still settle once.
Admission records bind order/fill effects to signed control heads. Keep post-acceptance
I/O failures ambiguous. No default operator/key/grant or signing API is installed.

Operator history uses locked atomic replacement with bounded capacity reserved for a stop.
Restart uses an external minimum-head receipt and detects missing required history; a fresh
subprocess verifies stop enforcement only. Raw research adapters remain unchanged. Actual
schedule hashing is additive; original calculator/schedule outputs and artifacts are preserved.

Verified **1,653 pytest + 115 subtests**, **346 remediation tests (45 new)**, **43 frontend
tests**, zero import violations, narrow mypy **45 files** and the two new modules with silent
import following. The unrestricted extended type check found seven existing errors in two
unchanged dependency modules. New files lint/format clean; global Ruff still has 1,723
findings / 85 format failures. Exact checks and limits: `remediation-progress.md`.

Phase 3 remains PARTIALLY COMPLETE. Exclusive session ownership, durable broker/feed/
portfolio/admission recovery, trusted clock/head/key provisioning, OS isolation, stop-delivery
failure handling, independent scheduling and complete runtime composition remain open.
Next experiment is exclusive session ownership plus recovery preflight. No commit/push,
provider/credential action, deployment, actual operator grant or release was performed.

## 2026-12-01 — Phase 2 F13 cumulative order-fee booking

Started at `8471928` with earlier F04/F09 work preserved; changes remain uncommitted.
Reproduced brokerage 40 versus an order cap of 20 with two tick fills, plus repeated
synthetic delivery-flat brokerage in the bar broker. Both initial regressions failed.

Added `india-order-cumulative-components-v1` (ADR-39): evaluate all six components on
exact cumulative executed turnover with the existing paisa HALF_UP calculator, then book
only the increases. Update fee state only on a successful fill; preserve separate order
caps and incremental reports through portfolio/lifecycle settlement. Record the policy and
cumulative turnover/cost in new evidence. Versions: bar V3, paper V6. Original calculators,
schedules and fixture bytes stay unchanged; compatibility tests pin legacy semantics.

Verified **1,608 pytest + 115 subtests**, **301 remediation tests (29 new)**, **391 focused
tests + 4 subtests**, **43 frontend tests**, zero import violations and narrow mypy **45
files**. New helper/tests lint/format clean; no new tracked-file Ruff diagnostics. Global
Ruff still has 1,723 findings / 85 format failures. The final full run passed after explicit
test-only legacy config/booking pins fixed one compatibility failure; fixture bytes remain
unchanged. Exact commands and delta delivery details are in `remediation-progress.md`.
Production tariff/
rounding and trade-style qualification, daily/per-security/delivery-debit fees, durable
fee/order recovery, independent heartbeat scheduling and governed sessions remain open.
Next experiment is operator authorization and durable stop with settlement still permitted.
No commit/push, provider/credential action, deployment or release was performed.

## 2026-12-01 — Phase 2 F09 immutable order-key binding

Started at `8471928`; F09 remains uncommitted. Preserved the untracked F04 expiry regressions,
historical audit files and unrelated attestation whitespace edit. No commits/pushes,
provider requests, credentials, deployments or release operations were performed here.

Reproduced silent duplicate success for changed quantity at broker and lifecycle boundaries.
Both now compare the full frozen request and raise `IdempotencyConflict` on changed terms.
Broker conflicts preserve financial/order state and have a separate counter. Local lifecycle
conflicts log/persist a halt, preserve the original order, and allow its legitimate fills.
Foreign broker bindings retain a distinct unresolved conflict status; key-only events are
quarantined and restart lookup cannot adopt them. Restore verifies the actual request key.
Exact retries still return the original current status and revalidate supplied approval.
Known-key checks precede new-placement test faults. Versions: bar broker V2, paper broker V5,
lifecycle snapshot V3 with V1/V2 reads (ADR-38). No historical costs or numeric policies changed.

Verified **1,579 pytest + 115 subtests**, **272 remediation tests (43 new)**,
**180 focused tests + 5 subtests**, **43 frontend tests**, zero import violations and
narrow mypy **44 files**. The first full run exposed a frozen identity fixture; a test-only
old-broker version pin preserves it unchanged. Final full run passed. New tests lint/format
clean; no introduced tracked-file lint. Global Ruff still fails (1,723 findings, 85 format
failures including unrelated whitespace). Exact checks/limits: `remediation-progress.md`.

Phase 2 remains PARTIALLY COMPLETE. Binding/counter durability, independent scheduling,
governed startup/shutdown, single-writer ownership and complete broker/portfolio/feed recovery
remain open. Retained-broker lifecycle restoration is a narrower guarantee. F13 fee scope
is the next bounded experiment, with explicit policy rather than guessed production defaults.

## 2026-12-01 — Phase 2 F04 global order expiry

Started from `57bb533`; concurrent commits arrived through `edb9747`. The previously
missing attestation helper is committed as `96179d0`. Broker commit `eeb713a` captured
the heartbeat implementation and contains v4 despite its v3 message. This batch did not
issue commits or pushes; new F04 regressions/final docs remain uncommitted. Tests cover
the working tree; historical artifacts/costs and earlier edits are preserved.

Reproduced three expiry bypasses: other-symbol quote, rejected quote and direct clock
advance. Added global `heartbeat(now)` plus the `set_simulated_time` hook and pre-validation
tick-time sweep. Validate aware monotonic time and normalize to UTC. Expire all due
ACKNOWLEDGED/PARTIALLY_FILLED orders, returning only newly terminal statuses. Partial fills,
fees, ledgers and pending settlement evidence remain intact. Keep strict age > TTL using
exact Decimal/microsecond arithmetic; reject nonfinite/non-Decimal TTL, retain explicit
None. No numeric production value or dependency changed. Version v4 and expiry policy
marker distinguish the model (ADR-37).

Verified 1,536 Python tests + 115 subtests; 229 remediation regressions (34 new here);
142 focused broker/quote/expiry tests; 43 frontend tests; import checker 0 violations;
narrow mypy passes 44 files. New tests lint/format clean; no introduced tracked-file lint.
Global Ruff remains failing: 1,723 findings / 84 files need formatting. Diff check passes.
Exact commands and limitations: `remediation-progress.md`.

Phase 2 remains PARTIALLY COMPLETE. No background scheduler, governed session, durable
startup/shutdown or fresh-process restore is claimed. Independent heartbeat scheduling,
accepted-time persistence, ownership and state capacity remain open. F09 conflicting
retry payloads is next; no provider/credential action, deployment or release occurred.

## 2026-12-01 — Phase 2 F03 execution quote admissibility

Started on `6eee891`; during the work prior granular commits appeared through `57bb533`.
Preserved that history, all working edits and historical audit/cost artifacts. F03 remains
uncommitted. The earlier protocol-commitment helper in `research/protocol/registry.py` is
also still uncommitted; it is needed by the attestation integration. Tests below exercised
the working tree, not a clean checkout of the new commits.

Reproduced crossed-book and unknown-book-age fills. Added explicit canonical book time/basis,
carried quality/session/clock/context into execution and enforced a frozen, hashed policy
at both conversion and broker consumption. Missing policy or processing/book clock fails
closed. Recheck chronology, receipt/book age and delivery lag, instrument/venue/lane/session,
price/depth validity and book rollback. Fresh book with old last trade is permitted; LTP
fallback has a separate age bound. Fills retain processing/receipt/book clocks and policy
hash. Model is `internal-paper-broker-v3`, policy schema v1 (ADR-36). No numeric production
limits or dependencies were added; source mapper leaves unqualified book clocks unknown.

Final checks: 1,502 pytest + 115 subtests; 195 remediation tests including 54 new here;
108 targeted quote/replay/broker tests; 43 frontend tests; import checker 0 violations;
narrow mypy passes 44 files. New policy/tests lint/format clean, no introduced tracked-file
lint. Global Ruff still fails: 1,723 findings, 84 files requiring format. Whitespace check
passes. Exact commands and limits: `remediation-progress.md`.

Phase 2 remains PARTIALLY COMPLETE. Real book-clock/session semantics, calibrated thresholds,
trusted operator composition and durable/bounded recovery remain open. Raw mapper output
is intentionally ineligible for execution. F04 heartbeat expiry is next. No commit/push,
provider/credential action, deployment or paid release was performed by this batch.

## 2026-11-30 — Phase 2 F02 quote replay liquidity

On HEAD `6eee891` with prior timestamp/reservation edits preserved, reproduced extra fills
from the same displayed quote across broker calls and feed recaptures. Added session-local
execution-content deduplication plus immutable provider/instrument source-reference and
raw-frame bindings. Forwarded provider/venue/frame identity in composition. New receive
time, capture metadata and provenance cannot replenish liquidity; changed depth at the
same last-trade time remains eligible as a distinct observation. Quotes seen before an
order or latency eligibility cannot later execute. Duplicates preserve clock monotonicity
and existing matching-instrument expiry. Conflicts are recorded without fills.

Versioned as `internal-paper-broker-v2` / `quote-content-and-source-once-v1` (ADR-35).
Preserved original artifacts, cost schedules and numeric assumptions. Fifteen initial
replay regressions failed; review also caught and corrected skipped expiry on duplicates.
Verified 1,448 Python tests + 115 subtests; 141 remediation tests including 23 new here;
43 frontend tests; 0 import violations; narrow mypy passes 44 files. New tests lint/format
clean with no introduced lint in modified tracked Python. Global Ruff still fails at
1,732 findings / 84 files needing formatting; whitespace check passes. Exact commands and
limits are in `remediation-progress.md`.

Phase 2 remains PARTIALLY COMPLETE. Session-local identities are retained without eviction;
fresh-process recovery, state capacity/ownership and provider book-update qualification
remain open. F03 quote eligibility is next. No commits/pushes, network/provider actions or
release in this batch; the cumulative timing/reservation/replay changes remain uncommitted.

## 2026-11-30 — Phase 2 F08 cash/exposure reservations

Extended the uncommitted timing batch on HEAD `6eee891`; preserved historical audit and
cost artifacts. Reproduced 2,376,000 of independently resting reference BUY notional against
1,000,000 cash through the replay runner. Removed pending SELL netting from BUY exposure
and target sizing, prohibited spending pending sale proceeds, and wired whole-book BUY
reference-notional reservations into sizing and journal evidence before each submission.
Pending sells still encumber held shares; invalid intent/reservation inputs fail closed.
Partial fills reserve only the remainder; confirmed cancellation/rejection releases it.

Added exposure/sizing policy identity markers and `simulation-pipeline-v3` (ADR-34).
Historical fixtures are byte-preserved; their test-only identity compatibility pins include
the old payloads. No operator thresholds, costs, dependency or broker behavior changed.

Verified 1,425 Python tests + 115 subtests, including 118 remediation tests (26 new here);
43 frontend tests; import checker 0 violations; narrow mypy passes 44 files. The first full
run's sole failure was the legacy identity test, corrected without editing its fixture.
New tests lint/format clean; no introduced lint in modified tracked Python. Global Ruff
remains at 1,732 findings / 84 files needing formatting. Diff whitespace check passes.
Exact commands and limits: `remediation-progress.md`.

Phase 2 remains PARTIALLY COMPLETE; F02 is next. These reference-price reservations do
not qualify concurrent, restarted or governed tick-driven sessions. No commits/pushes,
provider requests, deployments or paid release in this batch; timing/reservation edits
remain in the working tree.

## 2026-11-30 — OpenCode commit handoff and independent time gates

The owner requested focused commits before the next batch. OpenCode created `bd16f61`
(holdout store), `0012caa` (integration), `eb147a3` (tests), and `6eee891` (docs). Verified
their paths/history; nothing was pushed and historical audit evidence stayed untracked.
This timing batch starts from `6eee891` and remains uncommitted for review.

Implemented offline RFC 3161 verification with explicit pinned CA/policy, isolated OpenSSL
trust/configuration, signed accuracy bounds, domain-separated exact-content commitments,
locked atomic receipt attachment and read-only re-verification. No authority is configured
by default. Research/shadow protocols, separate AI specs/signals and prediction ledger
events now expose/enforce independent time eligibility. AI holdout writes supply India
scope. Forecast amendments cannot inherit original proof; originals remain separately
auditable. The reader verifies one snapshot and returns detached nested data.

New validity/AI evaluation schema versions record the contract without rewriting old
artifacts or cost schedules. Positive crypto/integration tests use a generated local
TEST-ONLY TSA; production independence is not claimed. Missing or late proof caps
confirmation while descriptive/engineering work continues. ADR-33 and research-protocol.md
document the operator receipt workflow and remaining trust/publication/archival limits.

Verification: **1,399 pytest tests + 115 subtests**, 95.61 s; **92 remediation regressions**,
including 23 new timing tests; **43 frontend tests**; zero import violations; mypy passes
44 files. New module/tests pass Ruff lint/format; no new lint diagnostics in older changed
code. Global baseline still fails: 1,732 lint findings; 84 files need formatting. Python
3.14.6, Node 20.20.2, OpenSSL 4.1.0; Python 3.12/clean wheel were not reproduced.

Five initial public-boundary regressions failed before integration. Final review extended
coverage to the separate AI evaluator and reader snapshot isolation. A docs-only patch
retry corrected an exact-heading mismatch. No TSA/provider/broker API was contacted by
NetOS, no credentials or trading policies changed, and no release occurred. Operational
Phase 1 remains open pending approved independent trust and a real prospective receipt;
Phase 2 execution cash/exposure reservations are the next code work.

## 2026-11-30 — Unified holdout exposure and mandatory freeze guard

Started from `a3a1c3b`; the earlier remediation and 13C prototype are now committed.
Both research holdout adapters use one locked atomic store. Scoped market/window overlap
survives ID/data/protocol changes and restart. Confirmatory freezes require their own root's
guard through persistence. Both legacy formats import monotonically without rewriting source
files; unknown scope remains unresolved and blocks all confirmatory markets. Corruption,
legacy reset/truncation/conflict and missing migrated inputs fail closed. Trial/evidence
reads do not write migration state; invalid evidence returns a failed verification result.

Regression-first result: 16 failures and one passing control; expanded to 21 new passing
tests, including real competing processes, freeze/write serialization and failed replacement.
Full suite: 1,375 passed + 115 subtests (94.54 s); remediation: 69 passed; focused related:
123 passed + 7 subtests. Import check: zero violations; mypy domain/shared: 43 files pass.
New store/adapter/tests pass Ruff lint/format; no introduced findings in older modified
modules. Global baseline: 1,743 lint findings, 84 files needing formatting. No frontend change
or rerun. Python 3.14.6; CI 3.12 and clean-wheel installation not exercised.

ADR-32 documents conservative legacy scope, POSIX/local-filesystem locking and coordinated
writer upgrades. Independent protocol/forecast time evidence remains the next Phase 1 gate;
execution defects, governance and paper qualification stay open. This batch was committed per owner request on 2026-11-30;
no external call/publication, credential change, deployment or historical audit rewrite.

## 2026-11-24 — First evidence-integrity remediation batch

Started from `ee7a796` with the owner's existing uncommitted 13C work preserved. Added
regressions before fixes (41 initial failures, one passing control), then implemented:
shared availability-aware replay/identity in both harnesses; availability-gated bar-clock
cycles; idempotent holdout declarations and monotonic exposure; atomic holdout/protocol
snapshots; shared prediction writer/reader chronology and frozen-field checks; delivery-lag
validation for revisions; and per-instrument quote readiness distinct from transport health.

New harness version IDs are v2; historical artifacts/cost schedules were not rewritten.
The legacy fixture remains byte-identical and has separate round-trip and v1-identity-pinned
behavior checks. Recorded the owner's paid-signal direction and reconciled README/roadmap
status without marking qualification gates complete.

Verification: 1,354 pytest tests + 115 subtests; 48 new remediation regressions; 43 frontend
tests; import check zero violations; narrow mypy passes (43 files). Existing global Ruff
baseline remains failing. Phase 1 registry reconciliation and independent freeze-time
evidence are still open; execution/governance/paper-release gates are unchanged. See
`remediation-progress.md` for details. No commit/tag, provider call or credential operation.

## 2026-09-27 — Cumulative Slices 1–4 reconciliation

Reconstructed one root-level project from the four user-supplied archives.
The archive contents are authoritative; existing local-only project contents
are preserved in the external recovery archive. Git history is retained.

See `slice-1-4-reconciliation.md` and `slice-1-4-file-audit.md` for the complete
reconciliation record. Original implementation logs are preserved verbatim in
`history/slice1/` through `history/slice4/`.

Slices 1–4 have been integrated. Slice 5 has NOT been started.

## Slice 4.5A — Repository verification and integration (session date 2026-09-28)
**Starting state:** uploaded NetOS.zip already contained an integrated tree (~30 commits) from
a prior reconciliation; original per-slice archives not supplied.
**Work:** independent verification (355 pytest tests passed; 352 via unittest; arch checker
0 violations x3 entry points); Stage 3 §2 surface checked (all present; Confidence is a
CandidateTrade field); scan for out-of-scope code (none; scaffolds empty).
**Reconciliation:** duplicate `NormalizationResult` renamed in Slice 3 alternate path;
`CostEstimate` split kept and allow-listed; two ingestion paths kept.
**Tests added:** `tests/integration/test_slice_4_5a_integration.py` (14): data->feature,
feature->Tier-1 (initial/unchanged/added/removed), provenance, cost independence (AST import
scan), unverified schedule guard, full chain determinism, duplicate-class guard.
**Failure/fix:** first determinism test failed — per-read `ingestion_time` provenance;
test corrected to fixed-raw-read semantics, behaviour documented, code unchanged.
**Final:** 369 passed (pytest), 366 (unittest), 0 violations.
**Limitations:** see repository-integration.md. **Next:** Slice 5 not started.

## Slice 4.5B — India equity cost schedule primary-source verification (session date 2026-09-29)
**Starting state:** 4.5A tree, 369/366 tests passing, 0 arch violations, schedule
`india-equity-v1-unverified` (`verified=False`).
**Work:** searched and fetched official primary sources for all six existing cost
components (NSE investor-education pages for STT/SEBI-fee/GST/stamp-duty; NSE circular
NSE/FA/73061 for exchange transaction charge; SEBI circular SEBI/HO/GSD/TAD/CIR/P/2022/0097
as GST corroboration). Compared each verified rate against the existing V1 constants.
**Finding:** five of six statutory/regulatory rates in V1 were already numerically correct
(STT, SEBI fee, GST rate, both stamp-duty legs) — now independently confirmed rather than
assumed. One component, the exchange transaction charge, was genuinely stale: V1's
₹297/crore predated NSE/FA/73061's revision to ₹307/crore, effective 2026-03-01 (before
today). Brokerage was deliberately left unverified (not a statutory rate; no single broker's
official rate card checked), consistent with the brief's explicit instruction.
**Code:** added `INDIA_EQUITY_SCHEDULE_V2_VERIFIED` (`india-equity-v2-2026-03-verified`,
`verified=True`) to `shared/costs/schedule.py`, registered additively in
`default_registry()`. `INDIA_EQUITY_SCHEDULE_V1_UNVERIFIED` left byte-for-byte unchanged.
No dataclass field added; per-component status recorded in the module docstring, the
schedule's `notes` dict, and `docs/cost-model.md`'s new Rate Verification Status table,
since a single schedule-level `verified` bool cannot itself distinguish "verified" from
"deliberately still an assumption" at component granularity.
**Tests added (12):** hand-calculated Decimal fixtures for delivery buy/sell and intraday
buy/sell against V2; a dedicated SEBI-fee unit-conversion test (₹10/crore → exact ₹10.00 at
₹1 crore turnover) and an equivalent exchange-charge test (₹307/crore); V1
preserved-and-still-selectable tests, including a fixed regression value proving V1's
exchange charge (74.25 on the standard fixture) did not drift when V2 was added.
**Verification:** 381 passed (pytest), 378 (unittest, historical +3 gap unchanged), 0
import-graph violations (both entry points).
**Docs:** `cost-model.md` (new Rate Verification Status table, rewritten
Provenance/Limitations), `cost-rate-verification.md` (new — full audit trail with sources,
URLs, effective dates), `slice-status.md`, this log.
**Limitations carried forward:** BSE's own exchange-transaction-charge rate not verified
(NSE-specific rate used; documented as a model gap, not fixed); GST base composition is
standard industry practice, not itemised by the primary source itself; brokerage remains
unverified in both schedule versions by design.
**Next:** Slice 5 not started (out of scope for this slice).

## Slice 5 — Research Harness Core
**Start state:** repository as uploaded after Slice 4.5B (378 unittest tests passing, 0
import-graph violations; 3 fixture-based tests need pytest, unavailable here).
**Implemented:** `research/harness/` (config/identity, replay, runner, execution translation,
portfolio, metrics, comparison, result, failures, jsonio), `research/contamination/guards.py`,
`research/experiments/store.py`. Reused `Experiment`, `EvaluationRun`, `SplitSpec`,
`ContaminationCheckResult`, `DecisionRecord`, `Fill`, `CandidateTrade`, `FeatureSnapshot`,
`PermittedUniverse`, `CostModel`; no domain contract modified.
**Key decisions:** (1) fills at the next bar's OPEN, consumed lazily when the loop reaches
that bar, so no lookahead is possible by construction; (2) deterministic string identities
(`exp_`/`run_` + hash), wall-clock excluded; (3) fail-closed defaults (FAIL_RUN on rejected
orders; no forward-fill of held-position marks unless `carry_forward_marks`); (4) cost
schedule required, never defaulted; future-effective schedule needs explicit acknowledgement;
(5) `DecisionRecord` emitted for fills only — its enum cannot express HOLD-with-candidate or
simulated rejections (documented, not changed); (6) `EvaluationRun.passed_pre_registered_criteria
=False` means NOT ASSESSED (also `criteria_assessment` in result.json).
**Tests:** +93 → 471 (unittest): 41 unit, 18 lookahead/isolation adversarial, 25
fault-injection, 9 synthetic end-to-end. 3 pytest-fixture tests run manually: pass.
**Defects found while testing:** none in prior slices; two harness/test bugs fixed during
development (non-deterministic `Experiment.created_at` leaking into artifacts; a test helper
treating an empty universe list as "use default").
**Limitations:** see `research-harness.md` (ingestion_time not an availability gate, unliquidated
mark-to-market, no PBO/CSCV/regimes, per-cycle O(N) snapshot-version hashing).
**Next:** not started — Slice 6 (Tier-2 momentum / Risk Engine) per the Stage 3 sequence.

## Slice 6 — Tier-2 momentum + Risk Engine + deterministic sizing + simulated broker
**Start state (measured):** uploaded repo through Slice 5; 471 unittest tests OK; import checker 0 violations.
**Built:** `data/features/{calendar,momentum,builders}.py`; `intelligence/baseline/tier2_momentum.py`;
`risk_execution/risk_engine/{config,context,engine}.py`; `risk_execution/sizing/sizer.py`;
`risk_execution/broker/{interface.py,adapters/simulated.py}`; `simulation/{config,runner,reconcile,result,artifacts}.py`;
arch-lint rules for the new boundaries; three additive `FailureCategory` members.
**Design decisions:** (1) `simulation/` leaf package keeps research isolated from execution (ADR-9);
(2) `RiskDecision.approved_qty` on APPROVE is a quantity *ceiling*, sizing alone produces quantities/OrderRequests;
(3) rebalance = first observation of a calendar month, computed from visible data only, carried in
FeatureSnapshot features; (4) strategy version id embeds a hash of its full config; (5) risk config has no
default thresholds; (6) drawdown halt latches in the runner and never self-clears; (7) `DecisionRecord` also
emitted for risk vetoes (`REJECTED_AT_RISK`), broker rejections and reconciliation failures; (8) pipeline artifacts go
in a `pipeline/` subdirectory so the Slice 5 store is untouched.
**Defects found/fixed during development:** test fixture produced negative low prices; my first end-to-end test
file overwrote the pre-existing Slice 5 `tests/integration/test_pipeline_e2e.py` (2 tests) — caught by comparing
per-module counts against a pristine unzip; the Slice 5 file was restored and mine is
`test_execution_pipeline_e2e.py`; `RiskConfig` initially capped gross exposure at 1.0 (relaxed to positive).
Mid-session the sandbox was reset and the working tree was lost; it was rebuilt from the uploaded zip and
re-verified (593 tests, 0 violations).
**Tests:** 593 passed (471 + 122). Import checker: 0 violations.
**Limitations:** see each doc; synthetic data only; NEXT_BAR_OPEN no-slippage fills; no regulatory approval implied.
**Notion:** Slice 6 entry written and verified by re-fetching the page.

## 2026-10-20 — Slice 7: order state machine & reconciliation hardening
**Baseline (measured):** uploaded `NetOS.zip` checkout: 593 unittest tests OK, import checker 0 violations; Slices 0-6 present;
`tests/integration/test_pipeline_e2e.py` (Slice 5) intact. pytest/ruff/mypy unavailable offline; stdlib `unittest` + `compileall` used.
**Audit:** domain `Order` transition table printed and documented; `simulation/` is a valid leaf (ADR-9), unchanged; Slice 6 test
asserts ACKNOWLEDGED->CANCELLED is invalid, so the contract was left as is and the gap recorded as an open decision.
**Built:** `risk_execution/order_lifecycle/`, `risk_execution/reconciliation/`, ADR-10 rules, simulated-broker `find_order_by_client_key`
/ `order_statuses` / `inject_fault`, runner integration (lifecycle manager, idempotent fill booking, per-cycle execution reconciliation,
halt -> run failure). `simulation.reconcile` now delegates to the shared comparison (messages identical).
**Defects found/fixed:** the Slice 6 "only sizing constructs OrderRequest" guard caught my first `restore()` (it built requests) ->
restore now takes the caller's original requests; runner regression (RECON order row lost) fixed by only aborting at submit when the
broker order id is unknown; halt now surfaces at the next settlement so live order rows are finalized first.
**Tests:** 672 passed (593 + 79: lifecycle 44, reconciliation 18, architecture/safety 13, pipeline 4). Import checker: 0 violations.
**Limitations:** see `order-state-machine-reconciliation.md` section 8 and 10.

## 2026-10-21 — Slice 7 acceptance closure (gap remediation)
**Baseline:** extracted `NetOS-slice-7.zip` (no `.git` inside, so its commit cannot be verified from the archive; the working checkout I
edited has `.git` HEAD 54cdff28 with the Slice 7 work uncommitted): 672 unittest tests OK, import checker 0 violations. The roadmap file
`NetOS_Post_Slice_7_Roadmap.md` and the delta archive were not among the supplied files (the delta was my own earlier output); the
brief's own gap list and Stage 1/3 documents were used as the contract.
**Cancellation (ADR-11):** Stage 3 §9 prose/diagram, Stage 1 FR-3 and §10 read; edge `ACKNOWLEDGED -> CANCELLED` added for broker-confirmed
cancels only; Slice 6 broker test and a lifecycle test superseded with rationale; 8 cancel tests (request-only, timed-out request,
confirmed unfilled cancel, partial-then-cancel, fill-after-request, late fill after cancel, either-order cancel/fill, duplicates).
**Fees / average cost:** per-fill charges, components, schedule version, provenance and three-way average cost; policy documented
(exact money, 1e-9 average-cost tolerance); 12 tests. **Provenance (11 tests):** event/correlation/source/time fields, snapshot v2 + v1
migration, clipped free text; defect found by my own test and fixed (raw broker text was stored unclipped in history/last response).
**Recovery (ADR-12):** atomic checkpoint, write-ahead gating, validated restore, `recover_after_restart`; defect found by test and fixed
(`mark_portfolio_applied` was not checkpointed). 16 restart tests incl. a fresh-broker test documenting the external-state dependency.
**Tests:** 717 passed (672 + 45). `unittest discover`, `scripts/check_import_graph.py`, `python -m shared.arch_lint.cli .`, `compileall`.
pytest/ruff/mypy unavailable. **Status:** PARTIALLY COMPLETE (roadmap unavailable; crash windows in docs §12).

## 2026-10-23 — Slice 7 final closure: idempotent portfolio settlement (ADR-13)
**Baseline verified on the supplied tree (NetOS_2.zip):** 717 unittest tests OK; import checker and `shared.arch_lint.cli` 0 violations;
`compileall` clean; pytest not runnable here (the bundled `.venv` is a different interpreter), ruff/mypy unavailable.
**Audit:** runner called in-memory `buy/sell` then `mark_portfolio_applied`; the portfolio had no fill identity and no persistence, so a
replayed pending fill would double-book. **Change:** `ResearchPortfolio.apply_fill` (fill-id idempotency, fingerprint, conflict ⇒ fail closed),
`snapshot/restore/restore_from_store` with checksum + independent ledger replay, `research/harness/portfolio_checkpoint.py`,
`simulation/settlement.py`, runner switched to `apply_fill`, additive `FailureCategory.PORTFOLIO_CHECKPOINT_ERROR`; direct `buy/sell`
unchanged for non-checkpointed use. **Tests:** `tests/unit/test_portfolio_settlement.py` (+21). A first draft of one test used a purchase
that exactly exhausted cash as an "insufficient cash" case — a test error, fixed in the test; the code was correct. **Result:** 738 pass.
**Docs:** §12a and ADR-13 added; simulated-broker cancellation text corrected to ADR-11; status updated. ADR-11 still pending operator ratification.
Notion not updated (see delivery note); no Slice 8 work.

## 2026-10-25 — Slice 8: Decision Journal & Observability (ADR-14)
**Baseline (NetOS-slice-7-final.zip, no .git available - history/status unverifiable):** 738 unittest OK; import checker and arch_lint 0 violations; compileall clean.
**Audit findings:** artifacts-only decision export; HOLD/no-trade had no DecisionRecord; `RiskCheckResult` held prose only (inputs/limits not
recoverable); `observability/*` were scaffolds. **Changes:** `observability/decision_log/{events,journal,recorder,query,redaction,verify}.py`;
`simulation/journaling.py`; runner wiring; `RiskCheckResult.evidence/evaluable` populated for every Risk Engine check; four additive `TerminalState`
members; `FailureCategory.JOURNAL_FAILURE`; `OrderLifecycleManager.halt_external`; `journal_ref.json` artifact; existing pipeline tests use a
test-only `JournaledHarness` that injects an explicit in-memory double. **Found/fixed during build:** str-mixin enums were stringified as `Cls.MEMBER`
by redaction (normalisation now strips enums at every depth); reconciliation-required exits skipped the reconciliation event (now emitted).
**Tests:** +49 (`tests/unit/test_decision_journal.py`, `tests/integration/test_decision_journal_pipeline.py`); 787 pass. No Slice 9/10 work.

## 2026-10-26 — Slice 9: Research Validity & Statistical Hardening (ADR-15..19)
**Baseline (uploaded NetOS.zip, git history present, clean tree):** 787 unittest OK; import checker and `shared.arch_lint.cli` 0 violations; compileall clean; pytest/ruff/mypy unavailable.
**Roadmap `NetOS_Post_Slice_7_Roadmap.md` was not in the workspace**; requirements taken from the Slice 9 prompt, roadmap acceptance not certified.
**Added (all new modules except one optional runner hook):** `research/protocol/` (frozen protocol + registry), `research/trials/` (hash-chained trial ledger, holdout registry),
`research/contamination/point_in_time.py` (availability ledger/replay; optional `ResearchHarness(availability=...)`, contamination report gains `point_in_time`),
`research/splits/plan.py` (walk-forward, purge/embargo), `research/stats/{pbo,regimes}.py`, `research/validity/{assumptions,metrics,quality,evaluation}.py`, `docs/statistical-validation.md`.
**Design choices:** availability is a sidecar contract, not a `MarketData` field (no hash/artifact drift); research cannot import the journal so links are string references; terminal liquidation is a separate estimate; no thresholds invented.
**Found/fixed during build:** purge cutoff logic initially clamped to train end (test caught it); my first walk-forward window counts forgot the inclusive data_end rule.
**Tests:** +50 (`tests/unit/test_slice9_validity.py`, hand-calculated PBO, purge, drawdown, volatility, entry/terminal costs under V1/V2); 837 pass. Synthetic evidence only. No Slice 10 work.

## 2026-10-26 — Slice 9 acceptance closure (ADR-20)
**Baseline verified on the checkout:** 837 unittest OK; both architecture checkers 0 violations; compileall clean; pytest/ruff/mypy still unavailable (pytest count of 840 could not be re-verified here).
**Added:** `research/validity/service.py` (`ResearchEvaluationService`), `research/validity/evidence.py` (`EvaluationEvidence.verify`), ledger lifecycle (`STARTED`, `lifecycle`, `attempt_id`, `logical_trials`, `unresolved`, `recover_unresolved`), `build_verified_report`, report schema `validity-report-v2` (validity verdict / criterion outcome / evidence class separated), per-attempt report files.
**Behaviour change (stricter, intentional):** legacy `build_report` can no longer yield a confirmatory verdict; one older test was updated accordingly (it asserted UNSUPPORTED/EXPLORATORY outcomes that now carry a LEGACY_UNVERIFIED label).
**Tests:** +25 (`tests/unit/test_slice9_closure.py`) covering protocol enforcement, holdout enforcement, trial accounting incl. interruption/tampering, report semantics. Synthetic data only; the `historical=True` fixtures only label provenance to exercise verdict logic.
**Limits:** see statistical-validation.md §11 (no locking, crash windows, no verified historical dataset). Slice 10 not started. Notion not attempted.

## 2026-10-30 - Slice 10: Operator Console v1 (ADR-21)
**Baseline (uploaded NetOS_2.zip; git metadata present, working tree already carried uncommitted Slice 9 closure changes - not committed by this session):** 862 unittest OK; both architecture checkers 0 violations; compileall clean; pytest/ruff/mypy unavailable; no network (npm/pip installs impossible).
**Inspected:** `observability/decision_log/{query,journal,events,redaction}`, `research/{experiments,validity,protocol,trials}`, `simulation/{runner,artifacts}`, reconciliation events; located artifact layout (`runs/<id>/`, journal root, `validity/`, `protocols/`, `trials/`).
**Decision:** stdlib read-only API + dependency-free ES-module frontend instead of React/Vite (offline sandbox); recorded as ADR-21.
**Added:** `console_api/{errors,store,readmodel,exports,server,__main__}.py`; `frontend/public/{index.html,styles.css,main.js,app.js,api.js,views.js,format.js}`; `frontend/tests/*`; `tools/build_ui_demo_fixtures.py` (synthetic, refuses non-empty dirs, writes `DEMO_MARKER.json`), `tools/build_ui_test_snapshot.py`; `tests/unit/test_console_api.py`; `docs/operator-console.md`; arch-lint rules (`console_api` registered as a read-only leaf in `shared/arch_lint/{rules,graph,checker}.py`).
**Found/fixed during build:** order grouping initially created a spurious empty order slot from uncorrelated broker events (replaced by alias-resolved slots; test asserts exact order counts); real-browser run found (1) horizontal overflow at 360px from unbreakable run IDs in headings (CSS `overflow-wrap`) and (2) auto-focus of `<main>` on first load preempting the skip link (focus now moves only on navigation); `/api` output now also scrubs absolute filesystem paths.
**Tests:** +51 Python (read-only property by tree-hash before/after crawling every endpoint and after every mutating method; traversal; corrupt/tampered/truncated/garbage journals; exports; secrets; loopback), 28 node, 64 browser checks. 913 unittest pass. No Slice 11/13 work. Notion not attempted; Markdown is the record.



## 2026-11-06 - Slice 11: AI Candidate-Signal Research Adapter v1 (ADR-22, ADR-23)
**Baseline (uploaded NetOS_3.zip; git present, HEAD 7c495da, working tree carried the Slice 10 redesign/earlier changes uncommitted - nothing committed by this session):** 913 unittest OK, 39 frontend node tests OK, import-graph 0 violations (system Python 3.12; the bundled `.venv` is Python 3.14 and was not used). pytest/ruff/mypy and a browser were unavailable.
**Inspected:** strategy interface, Tier-2, CandidateTrade, FeatureSnapshot, versions, contamination guards, journal events/recorder/redaction, runner, console API/frontend. Roadmap file absent.
**Decisions:** FeatureSnapshot left unchanged; context paired by id (ADR-23). Network-capable provider placed in new leaf `model_providers/` because an existing Slice 6 test forbids network modules inside `intelligence/` (ADR-22; that test was not weakened). Run-facing `strategy_version_id` of the overlay stays the baseline id (pipeline requires candidate/run equality); overlay identity journaled separately. `ModelVersion` default identity left unchanged; explicit id used.
**Found during build:** the journal redactor masks keys containing "token" (usage fields renamed `usage_*_units`); journal payload numbers are persisted as strings (read model coerces).
**Added:** see `docs/ai-disclosure-signal.md` §2. **Tests:** +80 (disclosures 17, AI component 33, pipeline integration 15, console 6, boundaries 9) + 4 frontend.
**Not done:** real disclosure ingestion, live Anthropic call, Slice 12, Slice 13 governance.


## 2026-11-07 - Slice 11 acceptance closure + NVIDIA provider
**Baseline:** the Slice 11 tree (993 unittest, 43 frontend node tests). git HEAD `7c495da` (Slice 11 and earlier work uncommitted; nothing committed by this session).
**Closure:** (1) `adjust_candidate` requires exact `input_snapshot_id` equality, reasons `SNAPSHOT_REFERENCE_MISSING/MISMATCH`. (2) `research/contamination/model_cutoff.assess_ai_model` wired into `ResearchEvaluationService.evaluate` (new optional `model_version`, `model_provenance`); `EvaluationEvidence.model_provenance` and report key `ai_model_provenance` are additive and absent for non-AI runs; `DisclosureOverlayStrategy` gained optional `cutoff` and a `model_provenance` property. (3) Prompt template v2: all interpolated values escaped, control chars dropped. (4) `SignalRecord.resolved_model_identifier(_status)`; both providers return `None` when the provider omits `model`.
**Provider addition:** `model_providers/nvidia_provider.py`, `model_providers/factory.py` (explicit selection), smoke script `--provider nvidia|anthropic|stub` with `--confirm-live`, exit codes 0/1/2. No dependency added.
**Tests:** +52 (closure 28, NVIDIA/selection/smoke 23, boundary 1). Final: 1045 unittest, 43 frontend. Both architecture checkers clean.
**Not done / not claimed:** real provider calls, real disclosures, endpoint/model-id verification against NVIDIA, Slice 12, Slice 13.

## 2026-11-08 - Slice 12 AI vs baseline evaluation
**Baseline:** uploaded NetOS tree, git HEAD `a80a41a`, clean; 1045 unittest OK, 43 frontend OK, import graph 0 violations (re-established, not assumed).
**Slice 11 closure audit:** (1) snapshot id exact-equality verified per signal in the evaluation (0 mismatches); (2) cutoff enforced per signal in evaluation (`MODEL_CUTOFF_OVERLAP`) plus `assess_ai_model`; (3) hostile text escaped, cannot close its element (tested); (4) provider-returned model id preserved, distinct from requested (tested); (5) docs/schema/prompt ids agree (tested). No Slice 11 contract change. Noted, not changed: AI arms share the baseline run id by design.
**Added:** `research/ai_eval/*`, `model_providers/replay.py`, `tools/ai_vs_baseline.py`, `tools/ai_vs_baseline_synthetic.py`, ADR-24, docs.
**Defects found and fixed during build (all by running the evaluation, none hidden):** synthetic disclosures all shared one late ingestion time so no signal had context (point-in-time gate correctly excluded them; fixture corrected); signal coverage used all cycles as numerator against BUY/SELL candidates (4.2); PBO partition count not dividing the cycle count; headline crashed when an arm failed; spec prompt-template id not covered by the frozen-config gate.
**Final:** 1121 unittest OK (+76), 43 frontend OK, import graph 0 violations.
**Not done:** real provider/data evidence, Slice 13.



## 2026-11-11 - Slice 13 multi-market live-data shadow & dual paper-execution harness
**Baseline:** uploaded tree, git HEAD `a80a41a` (Slice 11/12 work uncommitted in the tree, nothing committed by this session); 1121 unittest OK, both import-graph checkers 0 violations, re-run not assumed. Slices 7-12 and the console were inspected on disk, not taken from summaries.
**Added:** `markets/`, `prediction_ledger/`, `data/live/`, `observability/prediction_ledger/`, `research/prediction_eval/`, `research/confirmatory/`, `risk_execution/external_paper/`, `simulation/multi_market/`, `tools/multi_market_synthetic_demo.py`, Slice 13 arch rules, ADR-25..28, `docs/multi-market-shadow.md`, `docs/market-source-feasibility.md`.
**Found by existing guards and fixed (guards not weakened):** (1) `research` may not import `observability` -> split into neutral `prediction_ledger/` leaf (ADR-26); (2) execution path may not import `urllib` -> endpoint guard uses a strict regex; (3) duplicate class names across packages -> renamed (`PredictionEventType`, `Confirmatory*`).
**Blocked by design:** US internal execution (India-only cost estimate, ADR-25). **Not verified (no network):** every provider, platform, entitlement and right.
**Not done:** governance/promotion, real adapters, real AI predictions, console panel, any live data-shadow session or performance claim.


## 2026-11-12 - Slice 13A Indian market-data provider qualification & roadmap freeze
**Baseline:** uploaded tree, git HEAD `87b9973` (branch main; Slice 11-13 work uncommitted, nothing committed here); 1211 unittest OK (180 s), import-graph 0 violations; probe tests 2 OK.
**Inspected:** probe source and README, two operator reports in `indian_market_api_probe/reports/` (Groww, Upstox REST), `markets/readiness.py`, ADR-25..28, slice status. WebSocket reports and NDJSON were NOT in the repository; their facts come from the operator brief.
**Defects found:** probe reported Groww `SUCCESS` when only token generation worked; `authorized_redirect_uri` was redacted only by an ad hoc block (exceptions/NDJSON paths unguarded); NDJSON could not separate runs; "SUCCESS" stream label for after-hours frames.
**Changed:** `indian_market_api_probe/qualification.py` (new), `provider_probe.py` (v1.1.0), README, tests (+29: aggregation 15, redaction 7, decoder market-info 3, records 4). Docs: `docs/provider-qualification/*`, `docs/roadmap/*`, feasibility, status.
**Research:** official Upstox Analytics Token and Market Data Feed V3 pages retrieved by search; Groww/ICICI mostly third-party text; no official Terms pages retrieved. Everything marked unverified where unverified.
**Not done:** active-session test, use-rights request, 13B+ work, no ADR needed.


## 2026-11-13 - Slice 13B generic market-data infrastructure
**Baseline:** 1211 unittest OK, import graph clean (13A end state). **Added:** data/live/{quote,feed_contract,upstox_v3,capture,feed_pipeline}.py, feed_transports/, tools/upstox_feed_capture.py, ADR-29, import rules (+packages registered in graph.py/checker.py), tests/slice13b (47 tests), docs/market-data-feed.md, .gitignore captures. **Evidence class:** unit + synthetic integration only; frames are encoder-built, not provider recordings. **Not done:** live/active-session run, threshold selection, real authorize/connect exercise.


## 2026-11-13 - Slice 13C jurisdiction-neutral costs & Indian internal paper broker
**Baseline:** 1258 unittest OK (13B end state). **Added:** shared/costs/neutral.py, markets/cost_registry.py, risk_execution/broker/adapters/paper_internal.py, simulation/multi_market/paper_feed.py, rule `risk_execution -X-> data.live|feed_transports`, ADR-30, docs/internal-paper-broker.md, cost-model.md update, tests/slice13c. **Unchanged by design:** shared/costs/calculator.py, schedule.py, models.py, SimulatedBrokerAdapter (only +3 lines: `_make_fill` factory so Fill construction stays in simulated.py), simulation/runner.py. **Evidence class:** unit + synthetic integration (encoder-built frames).
