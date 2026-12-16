# NetOS — Audit reconciliation and remediation plan

## Current daily-loss enforcement — 14 December 2026 (ADR-73)

Implement the selected INR 200 stop as a signed opt-in captured ORB policy, with initial
cash as baseline, fee-inclusive bid valuation, latched entry cancellation and ordinary
later-book exits. Existing risk memory/recovery checks the derived observation, and account
receipts recognize the bounded cancellation action. See the [contract](daily-loss-stop.md)
and [verification progress](remediation-progress.md). Actual bound operator configuration,
qualified feed clocks/finalized minutes, intended-host rehearsal and other remaining gates
are still open; no actual paper activation or economic qualification.

## Current paper preparation — 14 December 2026

The owner confirms private Upstox quote/depth capture/retention/replay permission and selects
the seven numeric paper limits for the INR 10,000 account. Planning records retain these
choices without granting runtime authority. Blind forming-candle regression and retained
synthetic clock replay pass through both harnesses; actual market replay remains blocked on
source book-clock/finalization evidence and approved bound operator configuration/rehearsal.
See [progress](remediation-progress.md) and the [current packet](paper-first-session-rehearsal.md).
Hosted CI/publication and credential rotation remain open. No actual paper session or
economic qualification; audit/Phase 3 remain PARTIALLY COMPLETE.

## Current hosted CI qualification handoff — 12 December 2026

ADR-72 fixes npm's omitted market-observation tests and adds an independent frontend CI
job. Prepare an isolated local branch for the pending ADR-67–72 code. The actual public
repository's old main run fails lint; its successful old distribution run does not qualify
this unpublished tree. Public push/PR authorization and all hosted workflow results remain
open. See [qualification packet](qualification/2026-12-12-hosted-ci/README.md). Actual
permitted feed, approved operator rehearsal and credential rotation remain open; no paper
activation or economic qualification follows from this mechanical handoff.

## Current root lint/format increment — 12 December 2026

ADR-71 closes the configured lint/format baseline locally: retain the 100-column policy
and all E/F/I/UP/B rules, preserve literal values/import bindings and qualify reviewed
non-format warning corrections. No new suppressions/exclusions. Existing blocking CI steps
are configured; hosted execution remains separate. See [contract](lint-baseline.md). Actual
permitted feed, approved operator rehearsal, credential rotation and economic qualification
remain open; this does not activate paper trading.

## Current blocking typing increment — 12 December 2026

ADR-70 closes the scoped “widen mypy and make it blocking” mechanical item. Select 91
paper-core files across domain/shared/markets/risk_execution/governance, including
unannotated bodies and missing-import checks. Correct the 54 initial type errors, retain
runtime validation/financial policy and prove that every selected family rejects a bad
order quantity. Independent supported-Python CI is configured; hosted execution remains
separate. See [typing contract](paper-core-typing.md). Global lint/format, credential
rotation, actual permitted feed/operator setup and economic qualification remain open.
No actual paper activation follows from static typing.

## Current import-checker consolidation increment — 12 December 2026

ADR-69 closes the scoped “one import checker” mechanical item: migrate consumers to one
API/CLI and remove both script wrappers after proving equivalence. Missing/empty scan
roots previously return false clean; now they fail, as do malformed sources/arguments.
Existing rules/cycle algorithms are retained, with an independent dependency-free CI gate.
See [contract](architecture-checker.md). Global lint/format, broader blocking typing,
hosted CI evidence, credential rotation and actual feed/operator/economic gates remain
open. No actual paper activation follows from static architecture checks.

## Current secret/export hygiene increment — 12 December 2026

ADR-68 implements the scoped source/history/export scanning item with pinned Gitleaks,
redacted reports, narrow reviewed fixture/hash exceptions and real poison tests. Separate
security and distribution CI gates are configured; hosted execution is not inferred.
See [scope and commands](secret-hygiene.md). The older audit's credential exposure still
requires owner rotation/revocation evidence. Global lint/format, broader typing, checker
consolidation and actual feed/operator/economic qualification remain open. No paper activation.

## Current reproducible setup increment — 12 December 2026

ADR-67 bounds Python support to 3.12–3.14 and pins reviewed runtime, development and build
closures with SHA-256 locks. Drift checks precede installation; separate CI jobs cover all
supported minors and installed artifacts without relying on the inherited lint job. Exact
local evidence follows in `qualification/2026-12-12-dependency-locks/`. This closes only the
scoped Python/dependency mechanical item. The minimum-version suite reproduces an atomic-JSON
transient-memory defect; stream identical encoder bytes under the existing 8 MiB regression. Global lint/format, broader typing, checker
consolidation, secret scanning and actual feed/operator/economic gates remain open. See
[setup](../requirements/README.md). No actual paper activation.

## Current feed and operator rehearsal — 11 December 2026

**Still NOT COMPLETE.** ADR-66 locates and diagnostically replays the known project
recordings, inventories the proposed host/roots/approved inputs, and rehearses the full
captured ORB path with signed TEST-ONLY account/control roots, independent supervision and
operating limits. Target-flat, partial-stop/nonflat and operator-STOP cases reconstruct in
fresh Python without writes or reopening. This is synthetic engineering qualification.
Known recordings lack qualified source book clocks and finalized minutes; the operator
roots/component/key/retained-head bundle is unprovisioned. Actual paper activation remains
blocked on source permission/semantics/capture and approved operator setup. See
[first-session packet](paper-first-session-rehearsal.md).

## Current governed ORB-15 execution increment — 11 December 2026

**Still NOT COMPLETE.** ADR-65 closes the next bounded engineering component: opt-in
actual-entry fee-inclusive scenario/exposure/reserve ceilings and range-low stop/weighted-
entry target execution through the governed broker. Caps cannot grow after earlier books;
triggers latch, cancel entry remainders and emit ordinary risk/sizer-derived exits which can
fill only on later eligible books. STOP, operating bounds and truthful nonflat closeout
remain binding. Read-only reconstruction checks the original pre-fill budgets and captured
trigger history. This supersedes the execution omission below only for the explicit new
contract; signal-only mode remains available. Actual permitted bars/books/session clocks,
approved inputs and operator provisioning/retention/intended-host rehearsal remain the next
paper gates. No actual session, economic evidence or promotion follows. See
[execution contract](governed-orb15-execution.md).

## Current captured ORB-15 signal increment — 10 December 2026

**Still NOT COMPLETE.** ADR-64 binds typed finalized one-minute bars from the governed feed
journal to frozen ORB-15 features and deterministic candidates, ordinary risk/sizing,
one-entry suppression and fresh read-only reconstruction. Ordinary observations/quotes
cannot become bars; local processing times prevent retrospective availability. Explicit
signal expiry and actual fee-content binding are enforced. This closes the signal binding
component, not the offline contract's actual-entry scenario caps or range-low stop/target
execution in the governed broker. That is the next local engineering experiment. Actual
bar/book/session qualification, approved inputs and operator/operating/economic gates remain
open; no actual paper activation. See [signal contract](governed-orb15-signal.md).

## Current governed intraday increment — 10 December 2026

**Still NOT COMPLETE.** ADR-63 implements signed entry cutoff, pending-entry cancellation,
risk/sizer-derived daily liquidation and independent flat-deadline observations in the
existing governed internal-paper path. Missing books/partial exits retain actual holdings;
STOP, risk vetoes and operating bounds remain binding. Fresh read-only reconstruction
verifies policy decisions, order-time receipts and truthful flatness. This closes that
bounded closeout component, not full actual-feed/ORB strategy composition or operator
qualification. The next local step is the governed ORB-15 captured-feature/candidate binding;
permitted source/book evidence, approved instrument/risk/fee inputs and operator provisioning
remain required before actual paper activation. Mechanical/economic/paid-service gates stay
open. See [contract](governed-intraday-closeout.md) and
[verification](qualification/2026-12-10-governed-intraday/README.md).

## Current distribution increment — 10 December 2026

**Still NOT COMPLETE.** ADR-62 fixes F11's omitted application packages and console assets,
with sdist-to-wheel installation, isolated module/entry-point/HTTP regressions and a separate
3.12/3.14 distribution CI lane. This closes that bounded packaging item. Python support and
dependency locking, global lint/format, wider typing, checker consolidation and secret scanning
remain open. The latest research entry still awaits permitted history and executable-book
evidence. Phase 3, operating qualification, economic evidence and paid-service gates remain
open. Earlier dated findings/matrices are historical; see [distribution](distribution.md)
and [verification](qualification/2026-12-10-distribution/README.md).

## Current paired-evaluation increment — 10 December 2026

**Still NOT COMPLETE.** ADR-61 implements the offline comparison facility for ORB-15 versus
cash and a declared first-post-range-close baseline through both existing harnesses. It
retains failed arms, reports completed flat sessions net of booked fees, checks structural
inputs and provides a canonical-file research CLI. This closes comparison tooling, not
Phase 4 data qualification or Phase 5 economic evidence. The owner confirms permitted
history and recorded quote/book-time evidence are still pending. No actual paper session,
promoted strategy, profitability claim or AI/MCP connection. Phase 3 remains partially
complete; operational, mechanical and paid-service gates remain open. Earlier matrices and
findings below are dated history. See [paired evaluation](orb15-evaluation.md) and
[verification](qualification/2026-12-10-orb15-evaluation/README.md).

## Current ORB-15 increment — 6 December 2026

**Still NOT COMPLETE.** ADR-60 composes the existing ORB-15 screen with both offline
execution paths, frozen-prefix checks, range-low actual-entry brackets and explicit scenario
budgets. This closes the bounded research-adapter item listed in the preceding increment;
it does not qualify actual data, baseline/holdout results, a promoted strategy, governed
paper operations or economic skill. The dated earlier matrix and original November plan
remain historical. Phase 3 stays partially complete; Phase 5 now has an executable offline
research candidate but still lacks qualified comparative evidence. AI/MCP, provider/rights,
operator/operating, mechanical and paid-service gates remain open.
See [ORB-15 composition](orb15-composition.md) and its dated verification record.

## Current increment — 6 December 2026

**Still NOT COMPLETE.** ADR-59 implements the bounded **offline** intraday execution and
daily flat-deadline model in both existing public harnesses. This supersedes the open
implementation item in the dated 5 December matrix below; preserve that matrix and the
November baseline as historical records. Phase 3 remains partially complete: composition
with the governed internal paper broker, actual operator provisioning/retention and full
operating qualification remain open. Phase 5 still needs ORB-15 strategy/stop integration,
qualified permitted evaluation data, independent commitment and economic evidence.
AI/MCP access, provider/time/calendar/rights, mechanical and paid-service gates are open.
See [execution contract](intraday-execution.md) and
[verification](qualification/2026-12-06-intraday-execution/README.md).

Date: 20 November 2026 · Baseline: commit `ee7a796` plus uncommitted Slice 13C work
Inputs: `NetOS-project-review.md` (external audit), the repository archive, an independent read of the code.
Status: proposal for owner approval. Nothing here changes trading behaviour, limits or history.

## Current completion status — 5 December 2026

**NOT COMPLETE.** The November baseline and findings below are retained as the original
plan; they are not a current description of every module. The owner has authorized
remediation, selected a private ₹10,000 intraday paper path, and separately retained the
paid-signal product direction. Detailed dated implementation and verification are in
[remediation progress](remediation-progress.md); passing engineering tests do not close
operating, source-rights or strategy-evidence gates.

| Track | Current status | Remaining exit evidence |
| --- | --- | --- |
| Phase 0: baseline/product/security/external setup | Partial | Product direction and status reconciliation recorded; provider credential rotation and external rights/assessment are not evidenced complete. No agent commit/tag or credential rotation is claimed |
| Phase 1: research/data integrity | Core defect fixes implemented; operational evidence open | Availability poisoning, monotonic holdouts, chronology, feed readiness and timestamp-proof components have regressions. Real independent commitment-time authority and trusted source evidence remain unqualified |
| Phase 2: execution integrity | Core components implemented; qualification open | Reservation, replay liquidity, quote admission, TTL, retry binding and cumulative fee booking fixes exist. Actual clock/book/session/liquidity assumptions and complete operating coverage remain open |
| Phase 3: governed paper session | Partially complete | Signed authority, STOP, ownership, journalling, recovery, dispatch and operating bounds exist. Actual operator provisioning, independent retention, rollback/reopening and intraday execution/square-off remain open; no actual paper session has run |
| Mechanical track | Incomplete | Package/assets, bounded dependency locking, canonical architecture checks, secret scanning and bounded wider blocking typing are implemented locally; configured root lint/format pass locally; credential rotation/revocation and hosted CI qualification remain open |
| Phase 4: data qualification | Connectivity demonstrated; qualification incomplete | Upstox HTTP/WebSocket and a closing-auction capture exist. Intended-use rights, continuous-market/auction/pre-open/eligibility transitions, source history, instrument master, corporate actions/calendar and benchmark evidence remain open |
| Phase 5: strategy evidence | Exploratory work only | ORB-15 feasibility and a descriptive actual-day observation exist. Intraday harness execution, qualified evaluation, independent holdout commitment, prospective paper operations and sufficient economic evidence remain open |
| Phase 6: paid signals | Not released; gates open | Signal lifecycle/delivery scoring, qualified compliance/data licensing and release evidence remain required before customer service |

The next batch decodes known Upstox auction/pre-open fields without granting execution;
full intraday execution remains a separate acceptance step through the existing harness.
AI/MCP research orchestration is also unconnected. No percentage or completion date is
inferred from the test count. This addendum changes status reporting, not historical
results, financial limits, provider permissions or operator authority.

## 1. What I verified myself, and what I did not

Read directly in the code, confirming the audit:

| Finding | Confirmed by |
|---|---|
| F01 governance absent | all four `governance/**/__init__.py` are 0 bytes |
| F02 repeated ticks recreate liquidity | `paper_internal.on_tick` builds a fresh `_TickLiquidity` every call |
| F04 TTL needs a tick for the same instrument | `live` list filtered by `tick.instrument_id` before the TTL check |
| F05 revision bypasses lag check | `quality.py`: revision branch returns before the lag branch |
| F06 bad bytes keep feed "usable" | `feed_pipeline.py`: `supervisor.on_frame` runs before `map_frame` |
| F07 redeclare resets exposure | `ConfirmatoryHoldoutRegistry.declare` writes `exposed: False` unconditionally |
| F11 wheel omits packages | `pyproject.toml` explicit list has no `data.live`, `markets`, `prediction_ledger`, `console_api`, `model_providers`, `feed_transports` |
| F12 harness ignores availability ledger | `PipelineHarness` builds `HistoricalReplay(market_data)` |

Not independently examined: F08 (read only the start), F09, F10, F13, F14 to F16 detail. I did not re-run the test suite or the probes, so the audit's counts (1,305 tests, 1,760 lint findings) are its figures, not mine. Treat F08/F09/F10/F13 as likely-true until each has a failing regression test.

## 2. What the audit missed or under-weighted

1. **Live credentials sit in the project tree.** `indian_market_api_probe/.env` holds a populated Groww API key and secret and an Upstox analytics token. It is git-ignored and absent from history (checked), but it was inside the zip that was shared. Treat all three as exposed: rotate them. One older raw probe report also contains a one-time feed URL (expired by now, but delete it).
2. **The paper phase cannot show skill.** Tier-2 rebalances monthly and needs about 13 months of history. A three-month paper session is three decisions. Paper trading validates plumbing only. Evidence of an edge can only come from point-in-time historical data with corporate actions, which does not exist in the project yet. Data procurement is the critical path, not more engineering.
3. **The product fork is undecided.** Stage 1, RR-6 and the README say personal use only, "not a signal service". The audit records paid signals as the intended product. These need a written decision before either is built. Paid buy/sell signals in India raise a SEBI research-analyst question; get a qualified securities lawyer's read before any customer-facing work. I am not giving a legal conclusion.
4. **Status documents contradict the repo.** The roadmap says 13A "NOT STARTED" and names it the next action. The README says "Slice 13+ not started" and 1,121 tests. The repo has 13A and 13B committed and 13C uncommitted.
5. **Version drift.** Developed on Python 3.14.6, CI on 3.12, `requires-python >=3.11`, mypy and ruff target 3.11. Dependencies `requests` and `websockets` are unpinned with no lockfile. `pyproject` still describes "Cumulative Slices 1–4" and says "no runtime dependencies".
6. **Three import-checker entry points.** `scripts/check_import_graph.py` and `tools/check_import_graph.py` are byte-identical; CI runs a third (`shared.arch_lint.cli`). Confirm they apply the same rules, then keep one.
7. **Self-attested timestamps.** `ProtocolRegistry.freeze(frozen_at=...)` accepts a caller-supplied time, so "frozen before the window" cannot be proven. Anchor each protocol hash outside the process (signed git tag or a published hash). Ten bare `write_text` calls, including `holdouts.json` and the protocol freeze file, are not atomic.
8. **Repo hygiene.** 81 MB archive: a 136 MB `.venv` source, ten old slice zips, `build/`, caches, and a nested `.venv` and `.env` inside the probe folder.

Where I qualify the audit: the 1,760 lint findings are mostly line length. Set the line length to match the code and run `ruff format` as one mechanical commit; do not hand-fix. F14 (AI overlay has no economic link) is correct, but do not build an economic link yet; run the narrow information test first.

## 3. Plan

Every fix is test-first: write the failing regression test, then fix. No feature work (13D dashboard, 13F US lane) until Phase 2 is green.

**Phase 0 — today, no new code**
- Rotate Groww key/secret and the Upstox token; delete the old raw probe report.
- Commit the 13C work on its own branch and tag the baseline, so every later change is a diff.
- Write a one-page product decision record: personal autonomous trading vs paid signals, and which is the critical path.
- Reconcile roadmap, README and `slice-status.md` to the repo (13A/13B done, 13C in review).
- Start the long-lead items in parallel: Upstox written use-rights, history and corporate-action source, a lawyer consultation if signals stay in scope.

**Phase 1 — evidence integrity (research and data)**: F12, F07, F10, F05, F06, plus the older vs newer holdout registry merge and externally anchored protocol freezes.
Exit: poisoned availability, redeclared holdouts, backdated corrections, late revisions and malformed frames cannot affect an order, a mark, or a usable-feed verdict, through the public entry points.

**Phase 2 — execution integrity**: F08, F02, F03, F04, F09, F13 (fee scope per the chosen trading style).
Exit: reordered, partial, duplicate and restarted events keep cash and exposure inside limits at every intermediate state.

**Phase 3 — governed paper session**: F01 and F16 as one slice. A signed session authorization (hashes, instruments, limits, expiry, revocation) checked before every order and on restart; one composition boundary from feed to settlement; fresh-process recovery; bounded memory; single-writer lock.
Exit: stop during a partial fill blocks new risk and still allows reconciliation; crash at each boundary produces zero duplicate effects.

**Mechanical track (parallel, small commits)**: pick one Python version and test min and max in CI; pin dependencies and add a lockfile; complete package discovery plus static assets and an install-from-wheel test; ruff baseline; mypy scope widened and made blocking; one import checker; secret scan in CI.

**Phase 4 — data qualification** (calendar-bound, starts in Phase 0): active-session Upstox capture, rights confirmed, instrument master, 13+ months of point-in-time history, corporate actions, market calendar, benchmark policy.

**Phase 5 — evidence**: historical replay on the clean harness for the skill question; exploratory paper session for the plumbing question; freeze the confirmatory protocol before looking at outcomes.

**Phase 6 — signal policy and paid-service gate** (only if the decision record says so): signal lifecycle, delivery-aware scoring, compliance classification, data licensing, then service infrastructure. Zero engineering on the paid service before the compliance read.

## 4. Decisions I need from you

1. Primary path: personal autonomous trading, paid signals, or both with a stated order.
2. Python version to standardise on.
3. Line length (suggest 120) so the lint baseline can be cleared mechanically.
4. Initial universe, horizon (delivery or intraday), and the brokerage assumption to use.
5. Whether the nested `indian_market_api_probe` moves into `tools/` or becomes its own repo.

## 5. Delivery convention

Every change ships as a root-relative delta zip, built from the git diff against the tagged baseline, so `unzip -o <zip>` from the repo root adds new files and overwrites changed ones. `unzip -o` cannot delete or rename, so each delta also carries `DELETIONS.txt` listing files to remove with `git rm`. Zips never include `.env`, `.venv`, `.git`, caches, `build/` or other zips.
