# NetOS Roadmap — Slice 7 Onward

**Daily-loss enforcement, 14 December 2026 (ADR-73):** An explicit signed INR limit now
latches fee-inclusive daily loss against initial cash and reuses governed cancellation/
later-book exits. Read-only recovery rederives the observations. Bind the selected INR 200
limit in actual operator components; source clocks/finalized minutes and host rehearsal
remain unresolved. See [contract](../daily-loss-stop.md) and [verification](../remediation-progress.md).
No actual paper activation or economic qualification.

**Paper preparation, 14 December 2026:** Owner confirmation now covers private Upstox
capture/retention/replay permission and seven numeric paper limits. Blind candle tests and
retained synthetic replay pass; qualified actual feed clocks and concrete bound operator
configuration/rehearsal remain open. See [current progress](../remediation-progress.md).
No paper activation or economic qualification; earlier dated statuses below are historical.

**Hosted CI handoff, 12 December 2026 (ADR-72):** npm now includes all 47 frontend tests
and CI has an independent Node 24 job. Prepare an isolated local source branch; publishing
it to the existing public repository requires explicit owner authorization. Hosted results
on that revision remain open. See `docs/qualification/2026-12-12-hosted-ci/README.md`.
Actual permitted feed/operator rehearsal and credential rotation remain unresolved.

**Root lint/format, 12 December 2026 (ADR-71):** Configured Ruff gates pass locally with
unchanged rules/100 columns and bounded structural/runtime qualification. Original
artifacts remain immutable; source hashes require new approved component bindings. Hosted
CI and actual feed/operator/credential/economic gates remain open. See `docs/lint-baseline.md`.

**Blocking typing, 12 December 2026 (ADR-70):** The 91-file domain/shared/markets/
risk_execution/governance scope checks unannotated bodies and missing imports. Initial
type errors are corrected with runtime policy preserved; independent supported-Python CI
and real quantity poisons enforce the gate. Actual paper prerequisites remain unresolved;
see `docs/paper-core-typing.md`.

**Architecture consolidation, 12 December 2026 (ADR-69):** One canonical API/CLI,
legacy script deletions, invalid-scope refusal and an independent dependency-free CI gate.
Rules/graph algorithms remain unchanged. Actual paper feed/operator and credential rotation
remain unresolved; see `docs/architecture-checker.md`.

**Secret/export gate update, 12 December 2026 (ADR-68):** Pinned offline source,
reachable-history and export scanning plus poison tests and independent CI are implemented.
Credential rotation/revocation remains unverified. Actual feed/operator/economic gates
stay open; see `docs/secret-hygiene.md`. No paper activation.

**Dependency setup update, 12 December 2026 (ADR-67):** Supported CPython is bounded to
3.12–3.14 (default 3.14), with separate hashed runtime/dev/build locks and offline drift
checking. CI matrices cover every supported minor independently of static debt. Fresh
local installation, full-test and artifact evidence are recorded separately from hosted CI.
The min-version memory regression requires one shared atomic-JSON streaming repair.
Other mechanical and actual source/operator/economic gates remain open. See
`requirements/README.md`; no paper activation follows from package qualification.

**Feed/operator rehearsal update, 11 December 2026 (ADR-66):** Known recordings and operator
setup are now inventoried without requiring the owner to know paths. Full captured ORB
execution is rehearsed with signed TEST-ONLY account/control roots, independent monitor,
operating bounds, STOP, truthful flat/nonflat outcomes and fresh-process inspection. Actual
source book/finalization/permission evidence and approved operator provisioning are still
required; no actual paper activation. See `docs/paper-first-session-rehearsal.md`.

**Governed ORB-15 execution update, 11 December 2026 (ADR-65):** The explicit full policy
now adds actual-entry fee-inclusive caps, a non-increasing share ceiling and captured
stop/target triggers with risk/sizer-derived later-book exits. Fresh read-only inspection
checks the original budget and trigger history. STOP, source/risk/operating vetoes and
truthful nonflat closeout remain. Next: permitted actual data/instrument/session and
approved operator inputs, then intended-host first-session rehearsal and retention.
No actual paper activation or economic qualification. See `docs/governed-orb15-execution.md`.

**Captured ORB-15 signal update, 10 December 2026 (ADR-64):** Typed finalized minutes now
bind frozen ORB-15 features/candidates to the governed session, retaining risk/sizing,
STOP, one-entry suppression and fresh-process reconstruction. Next local experiment:
actual-entry scenario caps and range-low stop/target execution through that broker. Actual
source/book/operator and operating qualification remain open. This signal-only contract
neither inherits offline brackets nor activates a paper session. See `docs/governed-orb15-signal.md`.

**Governed intraday update, 10 December 2026 (ADR-63):** The existing internal-paper
path now supports signed entry cutoff, pending-entry cancellation, risk/sizing-derived
liquidation and independent flat-deadline observation. Actual partial/missing exits remain
nonflat; STOP and risk vetoes stay authoritative. Next local step is governed ORB-15
captured-feature/candidate composition; actual source/book/operator and operating gates
remain open. See `docs/governed-intraday-closeout.md`.

**Distribution update, 10 December 2026 (ADR-62):** F11 package/asset omissions are fixed
with bounded discovery, sdist-to-wheel clean installation and isolated console/import
regressions. A separate 3.12/3.14 distribution CI lane is added; hosted execution is not
claimed. Other mechanical, actual-data, operating, economic and paid-service gates remain
open. See `docs/distribution.md`; previous dated entries are retained as history.

**Paired-research update, 10 December 2026 (ADR-61):** ORB-15/cash/fixed-time entry
comparison tooling now runs through both public offline harnesses, with structural checks,
retained failures, net flat-session accounting and an explicit canonical-file CLI. Permitted
history and recorded quote/book-time evidence are still pending per the owner. Next obtain
and qualify those inputs, then run the exploratory comparison. No actual economic evidence,
paper activation or AI/MCP qualification. See `docs/orb15-evaluation.md`.

**ORB-15 composition update, 6 December 2026 (ADR-60):** The existing screen now emits
research candidates into both public offline harnesses. Replay independently binds the
frozen prefix, uses actual-entry range-low geometry and applies fee-inclusive scenario,
reserve and exposure caps with a non-increasing entry share ceiling. Next: qualified
permitted data and declared baseline evaluation, then governed actual-feed composition.
Original UI and default policy remain. No economic, paper-operating or AI/MCP qualification.
See `docs/orb15-composition.md`.

**Intraday execution update, 6 December 2026 (ADR-59):** Opt-in offline execution and
flat-deadline enforcement are implemented through both existing harnesses, with explicit
input contracts, subsequent book fills, fresh pipeline risk/sizing and partial-order fees.
Default delivery compatibility and actual-feed denial remain. Next: ORB-15 signal/stop
composition and permitted source qualification, then governed actual-feed paper composition.
No live paper session, AI/MCP connection or economic qualification. See `docs/intraday-execution.md`.

**Session-decoding update, 5 December 2026 (ADR-58):** Known CAS/pre-open and indicative
fields are decoded through the original mapper with strict wire/duplicate checks and
connection-specific segment reset. Actual capture unknown-field count falls from 74 to
zero; all ten quotes remain UNKNOWN. This is deny-only engineering evidence. Next remains
intraday entry/exit/square-off through the existing public harness and independent session/
eligibility/source/operator qualification. The audit plan is not complete; its current
matrix distinguishes implementation, operational qualification and economic evidence.

**Actual-data update, 4 December 2026 (ADR-57):** The original Command Centre now reads
actual Upstox observations alongside explicitly selected historical recorded views. No
replacement frontend or trading control. Actual closing-auction traffic exposes unmodelled
session extensions, now fenced UNKNOWN conservatively. Next is qualified CAS/pre-open and
instrument eligibility, then the existing harness's intraday execution/square-off contract
and approved operator composition. AI/MCP research access remains to be connected. Provider
connectivity does not close usage rights or operational qualification; no paper trade or edge
is established. See `docs/live-market-observation.md`.

**Revision:** Phase 3 operator preflight and operating bounds, 4 December 2026

**Owner research steering, 4 December 2026:** First private session targets this Mac,
internal broker and ₹10,000 virtual capital, with intraday strategy research. ADR-56's
ORB-15 screen is advisory feasibility only. The existing research harness refuses
intraday square-off; qualifying that execution contract is the next engineering batch,
followed by evaluation on permitted history. Proposed risk values are not approved
operator policy. Permission/capture and actual host/provisioning remain open. See
`docs/intraday-research-proposal.md`; no phase or operating gate is closed by this change.

**Document type:** Implementation roadmap and acceptance contract  
**Status:** 13A/13B qualification incomplete; 13C prototype under review; signed authority, exclusive ownership, durable accounting/feed recovery and current-authority startup inspection are implemented. Opt-in fresh composition, bounded dispatch and independent STOP/expiry heartbeat are implemented. Signed dispatch/feature policy, observed risk memory, physical gates and complete captured-observation decision traces support read-only reconstruction. Opt-in signed account/root mapping and external action receipts bind one account to one ledger within the pinned operator registry. Signed v2 dispatch enforces owner/heartbeat OS monotonic budgets and retains validated physical samples; independent synthetic process-stall/death tests qualify the exercised boundaries. Trusted provisioning/receipt retention, coherent rollback, clock/provider/history qualification, production external supervision, used-session reopening and operational qualification remain open. Reconciliation grants no execution permission. See `docs/remediation-progress.md` and ADR-52. No operational lane or paid-service release.
**Scope:** Slice 7 through the eventual bounded-autonomy operating model  
**Use:** A durable specification for implementing one slice at a time with Claude Code or another engineering agent

---

## 0. How to use this roadmap

This roadmap covers the sequence from Slice 7 onward. The actual repository's Stage 2/Stage 3 design, ADRs, `docs/slice-status.md`, and `docs/implementation-log.md` remain authoritative for what is implemented. Slice 13 is divided into gated delivery stages 13A–13F. Implementation exists for 13A/13B and the committed 13C prototype; provider rights, active-session qualification, governance and recovery remain open. See `docs/remediation-progress.md` for the current work queue. Do not infer that a roadmap stage is complete merely because its plan, commits or provider test evidence exist.

This document is intentionally about functionality, system behavior, evidence, and acceptance tests—not visual styling. The Operator Console slice specifies what the UI shows, what it must not do, its data contract, and when it should be built. Colors, typography, branding, decorative effects, and component styling are separate design decisions.

### Overall target

The owner's planned subscription delivers paid buy/sell signals; see `docs/product-direction.md`.
The current executor remains private research/paper infrastructure with its existing scope restrictions.
The historical personal-autonomy roadmap below does not authorize customer execution or paid release.

NetOS is intended primarily for researching, evaluating, and eventually trading Indian equities with personal capital. Slice 13 additionally establishes a **separate US-equities research/paper lane** so the live-data and paper-execution workflow can be exercised in a second market. US and Indian market results, strategies, currencies, benchmarks, cost models, and reports must remain separate; evidence from one market does not establish performance in the other. Sustainable net profitability is a goal to investigate, **not a result established by the current synthetic tests or reported slices**. Passing tests, a positive backtest, or a paper-trading period does not prove future profits. Live use additionally requires independently verified market-data, broker, contractual, regulatory, operational, and risk approvals.

### Non-negotiable architecture principles

1. **Boring core, replaceable brain.** Deterministic accounting, risk, sizing, order lifecycle, and reconciliation work and can be tested without an LLM.
2. **Intelligence cannot execute.** A strategy or AI component may emit a typed candidate and evidence-backed rationale. It cannot submit orders, choose final quantity, mutate risk settings, or bypass a veto.
3. **Risk and sizing remain distinct.** Preserve RR-1 through RR-9, the existing sizing boundary, and versioned configuration. Example thresholds are not approved live limits.
4. **Research stays isolated from execution.** Research may create candidate strategies and evaluations; it must not call into execution to place orders. Never weaken the import-graph checker just to pass a build.
5. **Fail closed on uncertainty.** An unknown submission outcome, material ledger mismatch, stale required inputs, broken invariant, journal-write failure, or unresolved state blocks new risk-increasing activity.
6. **Do not make unapproved policy choices.** Preserve `allow_exit_of_removed_instruments`; test both configured alternatives and leave the production policy open until explicitly decided.
7. **Reproducibility beats convenience.** Preserve versioned cost schedules and old artifacts. Keep V1 (`india-equity-v1-unverified`) for reproducibility and do not silently rewrite old experiments to use V2 (`india-equity-v2-2026-03-verified`). Brokerage, BSE exchange charges, and the full GST charge base have known verification gaps until resolved with primary sources.
8. **Evidence before claims.** Unit tests, synthetic fixtures, historical replay, paper results, broker-sandbox evidence, and live results are different evidence classes and must never be represented as equivalent.
9. **One slice at a time.** Inspect the actual checkout, record a baseline, implement only the scoped slice, run its tests, update docs, package the repository where possible, report exact results, then stop.
10. **No self-authorized promotion.** Parameter tuning, candidate generation, model changes, or strategy promotion must never automatically authorize live deployment or increased risk.

### Shared completion contract for every slice

A slice is `COMPLETE` only if all applicable conditions below are verified:

- All in-scope features and acceptance criteria are implemented; every deferral is named.
- Existing tests remain intact unless an approved requirement change justifies a change.
- New unit, integration, boundary, and failure-injection tests pass as applicable.
- The full configured test suite passes and the exact commands, test counts, skips, failures, and errors are reported.
- The architecture/import-boundary checker passes with zero violations. If unavailable or failing, report that honestly and do not claim full verification.
- Configured static checks (lint, type checks, etc.) are run. Missing tools are reported and not concealed.
- Existing end-to-end coverage—especially `tests/integration/test_pipeline_e2e.py`, if present in the actual checkout—is retained and run.
- Secrets, keys, credentials, account identifiers, and sensitive payloads are absent from logs, fixtures, screenshots, exports, and committed files.
- `docs/implementation-log.md`, `docs/slice-status.md`, and relevant design docs are updated. New architecture decisions receive an ADR.
- Notion updates are verified by re-fetching the page/content. If verification fails, state that and preserve Markdown as the durable source of truth.
- Repository continuity is explicit: checkout/commit hash, `git status`, whether a sandbox reset required reconstruction, and tested archive/package path and hash if created.
- Final status is precisely `COMPLETE`, `PARTIALLY COMPLETE`, or `BLOCKED`. Writing code alone does not establish completion.

### Evidence labels required in results

- **Unit/contract test:** a local function, schema, or boundary was checked.
- **Synthetic integration:** modules were connected using artificial fixtures.
- **Historical replay:** results used identified historical data with source and provenance recorded.
- **Paper trading:** a defined period of simulated market events ran with no real order submission.
- **Broker sandbox:** an actual broker-provided non-production environment was tested and identified.
- **Live pilot:** real orders and capital were used; forbidden until all gates and explicit approvals are met.

Do not call synthetic fixtures historical market data. Do not call a mock-broker test a broker integration test.

---

## 1. Roadmap overview

| Slice | Proposed name | Main outcome | Real capital permitted? |
|---|---|---|---|
| 7 | Order State Machine & Reconciliation Hardening | Order/fill/cash/position state remains correct during retries, late events, and failures | No |
| 8 | Decision Journal & Observability | Each trade and no-trade decision can be reconstructed from linked, versioned records | No |
| 9 | Research Validity & Statistical Hardening | Backtests control time leakage, repeated trials, transaction costs, and evaluation bias | No |
| 10 | NetOS Operator Console v1 | Private, read-only web UI for runs, trades, reasoning artifacts, risk, execution, research, and health | No |
| 11 | AI Candidate-Signal Research Adapter | Optional AI-generated signal annotations, isolated from risk and execution authority | No |
| 12 | AI-vs-Baseline Evaluation | Fair comparison of AI-assisted strategy variants with deterministic baselines | No |
| 13 | Multi-Market Live-Data Shadow & Market-Specific Paper-Execution Harness | Independently qualified US/India data lanes, internal paper execution, prediction evaluation and a traceable console; external paper comparators only where verified | No |
| 14 | Broker Adapter & Non-Production Integration | Replaceable broker interface tested with a mock and/or verified official sandbox | No |
| 15 | Operational Safety, Security & Recovery | Monitoring, stop mechanism, backup/restore, runbooks, and fault recovery | No |
| 16 | Live-Readiness Evidence Gate | Independent, documented go/no-go review for a possible restricted live pilot | No by default |
| 17 | Restricted Live Pilot | Narrow, human-authorized real-capital trial, only after all gates pass | Only after explicit approval |
| 18 | Bounded Autonomy & Continuous Assurance | Controlled ongoing operation, drift detection, staged rollout, versioning, and rollback | Only within separately approved limits |

The sequencing is intentional: reliability and records first; stronger research validation before claims about AI; provider qualification before market-data integration; generic market data before paper execution; internal paper execution before the trading UI and forward pilot; and an explicit independent readiness gate before any live pilot. Slice 13 is staged as 13A (provider qualification), 13B (market-data infrastructure), 13C (cost engine and internal paper broker), 13D (dashboard), 13E (India live-data shadow/paper pilot), and 13F (US/India dual-market completion and any verified external comparator).

---

# Slice 7 — Order State Machine & Reconciliation Hardening

**Status:** Implemented; see `docs/slice-status.md` for the delivered scope and closure history. The specification below is retained for traceability.
**Main achievement:** Orders cannot be duplicated, silently lost, or treated as settled while their state is uncertain.

## Features and scope

1. Define and enforce allowed lifecycle transitions, preserving the existing vocabulary where present: `CANDIDATE`, `APPROVED`, `SUBMITTED`, `ACKNOWLEDGED`, `PARTIALLY_FILLED`, `FILLED`, `CANCELLED`, `REJECTED`, and `RECONCILIATION_REQUIRED`.
2. Store a transition/event history with stable event/order/correlation IDs, timestamps, source, and reason.
3. Make submissions and broker events idempotent using durable IDs/keys or an equivalent verified mechanism.
4. Treat a timeout after sending a submission as **unknown outcome**, not proof of rejection. Never blindly retry a risk-increasing order whose first submission may have succeeded.
5. Handle repeated, delayed, out-of-order, stale, missing, and conflicting events deterministically.
6. Cover partial fills, multiple fills, cancellation requests, cancel/late-fill races, broker rejection, and conflicting terminal-state events.
7. Reconcile internal orders/fills with broker/simulator orders/fills and the portfolio ledger.
8. Detect mismatched fill totals, quantity, cash, fees, average cost, and positions using explicit Decimal/tolerance rules. A material mismatch enters a blocking state with actionable diagnostics.
9. Persist enough state or provide deterministic replay so a process restart does not assume volatile state survived.
10. Review the cross-cutting `simulation/` package and ADR-9 if they exist in the actual checkout. Preserve the import checker and record any required boundary decision in an ADR.
11. Preserve RR-1 through RR-9, versioned risk configuration, cost-model versions, and `allow_exit_of_removed_instruments` behavior.

## Required sandbox tests

- Happy path: candidate → approved → submitted → acknowledged → partially filled → filled.
- Valid cancel and reject paths, including cancellation after a partial fill.
- Full invalid-transition matrix: forbidden transitions fail without corrupting prior state.
- Duplicate submission with the same idempotency key creates no second simulated order or position effect.
- Broker/simulator accepts a submission but response is lost; recovery discovers the accepted order and does not double-submit.
- Duplicate fill event is delivered multiple times; cash, positions, fees, and fill totals change once only.
- Late fill after cancel request, late fill after cancellation acknowledgement, out-of-order acknowledgement, and repeated rejection scenarios.
- Restart at critical boundaries: before submission, after acceptance before response, after acknowledgement, and during fill accounting.
- Order quantity equals accepted fill quantity; an order is not marked filled until its complete quantity is accounted for.
- Cash/position/fill mismatch creates a blocking reconciliation state and blocks new risk-increasing orders.
- Risk veto cannot reach sizing/submission through the normal route or a direct/forged API call.
- Existing end-to-end pipeline and import-graph tests still pass.

## Acceptance gate

Failure-injection tests demonstrate that duplicate, late, missing, or conflicting events cannot silently duplicate or lose order effects; material mismatches block additional risk-taking; and order state is explainable after restart/replay.

## Explicitly out of scope

- No live broker integration.
- No choosing production risk thresholds or a removed-instrument exit policy.
- No treating unknown submission state as a rejection.
- No deleting or weakening tests merely to get a passing report.

## Deliverables

- Hardened order lifecycle/reconciliation code and regression tests.
- ADR for any confirmed architecture-boundary change.
- Updated implementation log, slice status, design notes, and tested package/archive if possible.

---

# Slice 8 — Decision Journal & Observability

**Dependency:** Slice 7 acceptance gate passes.  
**Main achievement:** A trade or no-trade decision can be reconstructed end-to-end from persisted facts rather than terminal text or generated explanations.

## Features and scope

1. Add a durable structured decision journal with stable IDs and explicit links among run, decision, candidate, risk decision, sizing result, order, fill, reconciliation result, and portfolio snapshot.
2. Record at minimum:
   - run/decision IDs, event and recording timestamps;
   - instrument and universe version;
   - strategy/version/config hash;
   - data snapshot ID/hash, bar times, and data availability time;
   - feature values or immutable feature snapshot reference;
   - selected/rejected candidate and HOLD/no-trade reason;
   - cost-model version and itemized assumptions;
   - risk-config version and each applicable RR-1..RR-9 result, inputs, configured limits/reference, and outcome;
   - sizing inputs, constraints, proposed and final quantities, and any limiting reason;
   - every order transition, submission attempt, broker/simulator event, fill, fee, and reconciliation result;
   - cash, positions, exposure, and P&L snapshots where relevant.
3. Use append-only or equivalently tamper-evident event semantics. Corrections are additional versioned events, not silent edits to history.
4. Link each record to the exact code/config/data versions. Define canonicalization for all hashes.
5. Support deterministic record reconstruction or replay. Missing references must be reported as missing rather than recreated using current data.
6. Provide structured logs, correlation IDs, controlled error codes, latency counters, data freshness, test/run IDs, and reconciliation-health metrics.
7. Distinguish event time, ingestion/recorded time, and data availability time where they differ.
8. Record vetoed candidates and no-trade outcomes as well as successful trades.
9. Scrub secrets and avoid unnecessary personal/broker-account data in logs and journal payloads.
10. Version journal schemas and provide compatible readers or explicit migration requirements.

## Required sandbox tests

- Synthetic end-to-end decision links data snapshot, features, signal, risk, sizing, order, fills, and final ledger state.
- HOLD/no-trade, veto, rejected order, partial fill, blocked reconciliation, and recovery cases retain enough diagnostics to explain the outcome.
- Querying a decision/event ID returns its complete linked chain and exact version/hash references.
- Duplicate event ingestion has no duplicate effect; missing or corrupted links are detected.
- Identical event sequences yield deterministic journal order; event time and ingestion time remain distinct.
- Canonical hashes remain stable for equivalent canonical records and change when material fields change.
- Seeded fake secrets do not appear in logs, exported records, or exception text.
- Prior-version fixtures are readable or fail with a clear migration message.
- Failure to persist a required decision/execution event blocks or fails the operation explicitly; there is no “successful but unlogged” trade.
- Slice 7 failure-injection and full pipeline regressions pass.

## Acceptance gate

Every state-changing synthetic trade can be reconstructed from data provenance to ledger result, and veto/no-trade cases can be explained. A required journal write cannot fail silently.

## Explicitly out of scope

- No UI-specific logic; journal is a backend contract.
- No hidden/private model chain-of-thought as an audit record. Store structured model outputs, inputs, source references, rule outcomes, and concise rationale.
- Plain console logs are not the system of record.

## Deliverables

Journal schema/query interface, observability/error taxonomy, failure-injection tests, updated data-flow/ADR docs, implementation log, and slice status.

---

# Slice 9 — Research Validity & Statistical Hardening

**Dependency:** Slice 8 provides reproducible journal and artifact lineage.  
**Main achievement:** NetOS can state what its strategy results do and do not support, with stronger controls against leakage, repeated testing, and unrealistic costs.

## Features and scope

1. Version an experiment protocol containing hypothesis, universe, date range, sampling, costs, benchmark, primary metrics, parameter search space, and holdout definition before confirmatory evaluation.
2. Enforce temporal integrity: no future prices, future corporate actions, revised data unavailable at decision time, future-derived features, or later-published information may affect an earlier decision.
3. Model data availability time separately from event time where relevant.
4. Implement chronological train/validation/test and/or walk-forward evaluation; use purging/embargo where overlapping labels or the strategy design requires it.
5. Track all trials and address multiple testing/selection bias. Evaluate CSCV/PBO or a documented alternative, and mark results unreliable where sample assumptions are unsupported.
6. Add regime segmentation where justified by data and predeclared or otherwise defensible rules: volatility, trend/sideways conditions, liquidity, drawdowns, and stress periods. Do not choose segments simply because they make results look better.
7. Include realistic entry **and exit** costs, turnover, taxes/fees, and liquidity/slippage assumptions supported by available sources. Unverified elements remain explicit and separately configured.
8. Compare against versioned Tier-1 equal-weight buy-and-hold and Tier-2 12-1 momentum baselines where applicable.
9. Report metrics with sample counts and limitations: net return, benchmark-relative result, drawdown, volatility, turnover, exposure, cost drag, and other metrics justified by the design. Do not claim significance unless tested appropriately.
10. Surface data-quality gaps, missing bars, survivorship/universe bias, symbol changes, and corporate-action limitations as visible warnings/errors.
11. Freeze experiment outputs and link them to dataset hash, code/config, cost version, benchmark, journal, and evaluation protocol.
12. Prevent a repeatedly reused holdout from being labelled untouched; distinguish exploratory from confirmatory runs.

## Required sandbox tests

- Poisoned future data and future-derived features are rejected or fail the contamination check.
- A record with availability time after decision time is excluded even if its event time is earlier.
- Chronological partition tests verify no unintended train/test overlap and correct purge/embargo behavior where enabled.
- Synthetic universe-change/delisted-instrument fixture exercises documented inclusion rules rather than silently dropping inconvenient instruments.
- Hand-calculated Decimal fixture checks entry and exit cost outputs under each cost schedule version.
- Experiment metadata records all parameter trials including failed trials.
- CSCV/PBO or chosen equivalent passes toy fixtures and reports unsupported/small-sample states honestly.
- Hand-calculated fixtures verify drawdown, turnover, benchmark-relative return, and cost drag.
- Same versioned inputs reproduce the same output within documented numeric tolerance.
- Synthetic data are visibly labelled synthetic; historical-data runs have source/version and ingestion checks.
- Existing Tier-1/Tier-2 and replay regression tests pass.

## Acceptance gate

Contaminated or improperly partitioned experiments are detected. A clean synthetic example evaluates reproducibly, net of configured entry/exit costs, and discloses sample size, trial count, data gaps, and uncertainty. **This slice does not set a profitability threshold.**

## Explicitly out of scope

- No tuning on final holdout while still labelling it untouched.
- No retroactively selected “pre-registered” performance threshold.
- No claim that a backtest, PBO, CSCV, or high Sharpe guarantees future results.

## Deliverables

Versioned research protocol, contamination checks, robust metrics and reports, toy fixtures with hand-calculated answers, and a report of data/cost assumptions still unverified.

---

# Slice 10 — NetOS Operator Console v1 (Web UI)

**Dependencies:** Slice 8's journal/read contract and Slice 9's evaluation contracts are stable. Build this **before Slice 13 paper trading**.  
**Main achievement:** An operator can inspect what NetOS did, the recorded reasons and inputs, what happened afterward, and where the evidence came from—without the UI having authority to trade.

## Product form and release boundary

Build a **private, responsive web application** connected to persisted NetOS runs, decisions, execution records, research artifacts, and system-health records. Follow the repository's existing documented stack and architecture; do not introduce a new framework or database without recording the rationale and checking the Stage 2/Stage 3 design. V1 must work with synthetic fixtures and historical/replay artifacts. It must not depend on a live broker or live market feed.

This slice does not freeze colors, fonts, brand, gradients, animations, cards, or other visual styling. It freezes content, behavior, data semantics, permissions, and acceptance tests.

## Required pages and features

### 10.1 Overview dashboard

Show, when present in source records:

- selected environment/run and run status;
- data source, date range, last update, freshness, and explicit evidence label (synthetic, historical, paper, broker sandbox, or live);
- portfolio value/equity, available cash, exposure, open positions, realized/unrealized P&L, benchmark comparison, and drawdown for the selected run and period;
- recent decisions/trades, no-trade/veto counts, order-state summary, and unresolved reconciliation events;
- stale data, failed jobs, journal gaps, warnings, blocked safety state, and reconciliation health.

Every aggregate is traceable to source records and a documented period. Missing fields display `unknown`/`unavailable`, not zero or fabricated values.

### 10.2 Run explorer

- List replay/evaluation runs with run ID, timestamp, strategy/version, dataset window, universe, cost-model version, config versions, evidence class, status, and supported metrics.
- Search/filter/paginate by date, instrument/universe, strategy/version, run type, status, and outcome where data support it.
- Show failed runs and their diagnostic artifacts, not only successful ones.
- Make synthetic fixtures unmistakable so test numbers cannot be mistaken for live or historical results.

### 10.3 Trade and decision explorer

For each candidate, no-trade, veto, approved order, filled order, or failed order, show applicable details:

- decision/run/candidate/order IDs and instrument/session context;
- strategy/version/config and dataset/snapshot identity;
- data timestamps and availability time, features, provenance/source reference, and deterministic signal/formula inputs;
- structured selection/rejection rationale and alternatives where recorded;
- each applicable risk rule result, actual inputs, configured limit/version, and the exact pass/veto reason;
- sizing inputs, constraints, proposed/final quantities, and any difference explanation;
- estimated versus realized costs, fills, cash/position effects, and P&L calculations;
- order events, reconciliation state, missing records, and linked logs/artifacts.

Provide a timeline from data availability → feature calculation → strategy signal → risk check → sizing → submission/status → fills → reconciliation. Distinguish event time from recorded time. Missing data must not be inferred from today's values.

### 10.4 Risk and safety view

- Show RR-1..RR-9 results and the exact risk-configuration version.
- Display drawdown-latch state, exposure/position constraints, blocks, broker/ledger mismatches, and unresolved states.
- Explain a pass/veto from stored rule outcomes and inputs, not a generated after-the-fact story.
- Make clear that example/default thresholds are not approved live risk limits until specifically approved.

### 10.5 Research and evaluation view

- List experiment IDs, hypothesis/protocol, baseline/strategy versions, dataset, date partitions, trial count, costs, benchmark, and data warnings.
- Show supported metrics with sample counts, comparison periods, definitions, and caveats.
- Compare Tier-1 and Tier-2 using matched windows/cost assumptions where valid.
- Show failed experiments and contamination, small-sample, holdout-reuse, cost/data-verification, or provenance warnings.
- Never market the result as proven alpha or a profit forecast.

### 10.6 Order, fill, and reconciliation view

- Inspect each order's lifecycle and idempotency/correlation identifiers.
- Group partial fills and show quantity, price, time, and fees.
- Compare simulator/broker view with internal state and show every unresolved difference.
- Expose retries and recovery events. Never hide an unknown outcome behind a simplified “complete” label.

### 10.7 Health, provenance, and audit view

- Show last successful/failed ingestion, data freshness, run/job status, journal completeness, reconciliation health, and build/test metadata when available.
- Link to structured diagnostics and immutable run/decision artifacts.
- Show strategy, code, data, cost, and risk-config versions/hashes relevant to the record.
- Allow export of selected records/timelines or filtered data to JSON/CSV, retaining IDs, timestamps, version info, evidence labels, and source references.

### 10.8 Query, permission, and interaction requirements

- Keep the app private and follow the repo's authentication/deployment plan. For local-only use, document the trust boundary and don't bind to an untrusted network accidentally.
- Provide explicit loading, empty, stale, unavailable, partial-data, and error states.
- Use pagination/limits for large event histories.
- Filters, selected run/trade, timestamps, and metric definitions must remain consistent across linked pages.
- Read via a stable query/read-model/API boundary. UI code must not import execution internals or mutate execution state.
- Display the environment label wherever trade/portfolio metrics appear.

## Explicitly out of scope for Slice 10

- No submit/modify/cancel-order buttons.
- No live broker credentials, real-money actions, or automatic deployment controls.
- No editing risk limits, sizing rules, or the removed-instrument exit policy.
- No strategy promotion, “go live” button, or UI-driven self-modification.
- No public SaaS/multi-tenant service, crypto token/unicorn listings, social agent leaderboard, wallet connection, or unrelated dashboard features.
- No fabricated prices, holdings, orders, risk explanations, or zeros for missing data.
- No use of generated prose as the audit record. Rationale must be tied to stored inputs, rule results, structured outputs, and evidence references. Do not require exposure of hidden/private model chain-of-thought.
- No visual styling commitments in this requirements slice.

## Required sandbox tests

1. Fresh synthetic fixture records load all principal views: overview, run list, decision detail, risk, research, order/fill timeline, and health.
2. Clicking a decision links to the exact run, data snapshot, strategy/config, risk result, sizing result, order, fills, and reconciliation record.
3. HOLD/no-trade and vetoed decisions are visible and explainable; only listing completed trades fails the test.
4. Missing values show unknown/unavailable, not `0`; estimated costs are distinguishable from realized costs.
5. Synthetic fixtures have a persistent synthetic label on overview and detail pages.
6. Stale data, failed runs, partial fills, uncertain submissions, and reconciliation mismatches appear in the correct warning/blocking state.
7. Filters, sort, pagination, date/time handling, and detail navigation return consistent records.
8. Displayed aggregates/charts (if used) reconcile with raw detail records and documented formulas.
9. Read-only boundary test proves no UI action/API route creates, changes, or cancels orders or mutates risk/execution config.
10. Unauthorized requests are denied; secrets never appear in client payloads or browser-visible errors.
11. JSON/CSV exports match selected records/filters, preserve provenance, and exclude secrets.
12. Loading, empty, error, stale, and partial-data states function; basic accessibility semantics and keyboard interaction are tested.
13. Core content and controls work at documented desktop and mobile viewports without critical clipping or horizontal overflow. Record actual tested dimensions.
14. API/read-model tests prove UI queries cannot invoke strategy execution, bypass risk, or submit orders.
15. Backend regression and architecture/import-boundary suites pass.

## Acceptance gate

Using only local synthetic/replay data, an operator can inspect a run, open any trade or no-trade, trace the complete decision-to-ledger path, inspect risk and assumptions, find a mismatch, and export the audit record. Environment, evidence class, unknown/stale data, and warnings are unmistakable. The app has no trading or risk-editing capability.

## When/how much

This is the first usable UI slice. Build it **after Slice 8 and Slice 9, before Slice 13 paper trading**; do not delay it until broker integration. Slice 13 extends these views to active paper sessions instead of replacing the audit contract. V1 must provide the pages and read-only behaviors listed above; live controls, multi-user operations, deep analytics, alert acknowledgements, and strategy promotion workflows are not part of v1 unless separately approved in a future slice.

---

# Slice 11 — AI Candidate-Signal Research Adapter

**Dependency:** Slice 8 journal and Slice 9 evaluation/contamination controls are stable; the UI can inspect research artifacts.  
**Main achievement:** An optional AI signal becomes a versioned, point-in-time-safe research candidate without gaining execution authority.

## Features and scope

1. Add a replaceable interface that can be enabled/disabled independently of Tier-1/Tier-2.
2. Before implementation, choose **one narrow first use case**—for example timestamped corporate-announcement/news classification for a defined universe. Do not build an open-ended trading agent.
3. Record source identity/reference, event time, publication time, ingestion/availability time, instrument mapping, duplicate-group ID, provider/model version, prompt/template version if relevant, output schema version, and defined confidence semantics.
4. Require strict typed outputs including explicit `NO_SIGNAL`/`UNKNOWN`. Reject malformed, out-of-range, unsupported, missing, or unmapped outputs.
5. Retain source text or permitted immutable reference/hash sufficient for audit, subject to licensing, privacy, and retention terms.
6. Enforce point-in-time availability: an event may influence only decisions after it became available to the system.
7. AI output remains a feature/annotation/candidate. Existing deterministic strategy, risk engine, sizing, and broker boundaries keep their exclusive responsibilities.
8. Add timeout, bounded retry, rate/cost limit, deduplication, provider-failure, and no-signal fallback behavior.
9. Keep offline tests possible; unit/sandbox tests must not require credentials or paid API access.
10. Persist reproducibility metadata without treating a model output as source-of-truth evidence.
11. Make unavailable, malformed, low-confidence, and successful outputs distinct. Missing output cannot turn into a positive signal silently.

## Required sandbox tests

- Valid positive/negative/neutral/no-signal output parses correctly under a fixed schema.
- Malformed JSON, forbidden extra fields, missing fields, invalid instruments, and invalid confidence/ranges are rejected.
- Timeout, rate limit, provider failure, and retry exhaustion produce documented no-signal behavior; baseline still runs.
- Duplicate announcements are deduplicated according to a documented key without erasing distinct source identities.
- A future-availability event cannot affect an earlier decision, even if event time is earlier.
- Prompt-injection instructions in source content cannot change the output schema or grant execution permissions; content remains untrusted.
- Versioned input and deterministic stub output reproduce the same journal artifact.
- AI adapter cannot create executable orders, final quantities, or risk approvals; direct-bypass attempts fail.
- Secrets and sensitive provider payloads do not leak into logs or fixtures.
- AI-disabled mode preserves baseline decisions/outcomes, except explicitly documented journal metadata.

## Acceptance gate

AI produces validated, versioned, point-in-time-safe research annotations; failures degrade to explicit no-signal; neither valid nor malformed model output bypasses risk, sizing, or execution. **No alpha or profitability claim is made by this slice.**

## Explicitly out of scope

- LLM-selected quantity, live order submission, or risk-limit modification.
- Autonomous strategy/code changes or automatic activation of model output.
- Hardcoded keys or test dependence on an online provider.
- Claims of comprehensive news coverage without provider, terms, timestamp, and coverage verification.

---

# Slice 12 — AI-vs-Baseline Evaluation

**Dependency:** Slice 11 emits reproducible outputs; Slice 9 evaluates them without leakage.  
**Main achievement:** Establish whether the AI feature adds measured out-of-sample value against deterministic baselines after comparable constraints and costs.

## Features and scope

1. Write the hypothesis, primary metrics, minimum evidence required, and analysis plan before final confirmatory evaluation; track all explored variants and negative outcomes.
2. Compare at least Tier-1 equal-weight buy-and-hold, Tier-2 12-1 momentum, and the same applicable deterministic strategy with the AI feature enabled. Match eligible dates, universe, execution assumptions, and cost model wherever comparisons are valid.
3. Include an AI-off control proving the underlying baseline is unchanged.
4. Use chronological walk-forward or equivalent time-ordered evaluation with confirmatory data kept separate and appropriate purge/embargo.
5. Track coverage, publication/availability delay, missing events, model/provider version, provider failure rate, latency, per-decision cost, turnover changes, cost drag, and exposure differences.
6. Measure incremental result and uncertainty, not just raw return. Report period/regime breakdown where sample supports it.
7. Separate signal-classification/forecast quality from portfolio outcomes and define each metric correctly.
8. Record a promotion decision (`REJECT`, `RESEARCH_ONLY`, or `ELIGIBLE_FOR_PAPER_REVIEW`). It cannot enable live deployment.

## Required sandbox tests

- AI-off produces the baseline decisions and results on identical inputs.
- Matched-window/cost validation rejects or warns on incomparable result sets.
- Temporal split and availability-time checks remain in force in this path.
- Synthetic constructed-signal and noise-only fixtures test report behavior without implying real-world generalization.
- Missing/late events, outages, and model-version changes appear in report metadata.
- Variant/trial accounting includes failed runs; nothing is silently omitted.
- Aggregate metrics reconcile to journal/ledger source records.
- Results regenerate from the recorded dataset, model/output, cost, config, code, and protocol versions.
- Promotion metadata cannot change risk settings or deploy a strategy.

## Acceptance gate

A reproducible report states supportive, inconclusive, or adverse evidence under the declared protocol, including uncertainty and data coverage. A finding of “no incremental benefit” is a valid outcome.

## Explicitly out of scope

- Choosing the best-looking date range/metric/model after seeing results.
- Claiming superiority from synthetic or in-sample-only data.
- Letting a positive result automatically enable deployment.

---

# Slice 13 — Multi-Market Live-Data Shadow & Market-Specific Paper-Execution Harness

**Dependency:** Slices 7–12 must be reconciled against the actual repository and provide sufficient deterministic risk, execution, journaling, research-validity and console foundations. Each market's actual data source, usage rights, timestamps, coverage and delivery characteristics must be verified before its live-data-shadow lane is represented as operational. External paper platforms are optional, market-specific comparators; they must separately pass API, account, instrument, endpoint, fill-semantics and contractual checks before use.  
**Main achievement:** NetOS runs independent US-equity and Indian-equity live-data shadow lanes with market-specific strategies, configurations and reports. Tier-1 and Tier-2 use NetOS's internal simulated broker. Where an authorized external paper platform is available, a separately accounted comparator may mirror eligible paper order intents. For the initial Indian pilot, the NetOS internal paper broker is the required execution path; an Indian external paper broker is not a prerequisite. AI predictions are frozen and evaluated independently. No real orders or capital are used.

**Current execution status:** Slice 13 is not yet complete. Provider qualification evidence exists for preliminary Upstox REST and after-hours WebSocket tests, but no production adapter or active-session data-quality qualification has been completed. See the staged delivery plan and provider evidence below.

## Approved Slice 13 architecture decisions

The following choices are approved for this slice:

1. **Markets:** Operate two independent market lanes: `US_EQUITIES` and `IN_EQUITIES`. They have separate instruments/universes, exchange calendars, time zones, currencies, symbol/identifier mappings, corporate-action handling, strategy configurations, risk configurations, cost schedules, benchmark definitions, session IDs, evaluation protocols, and reports. Software components may be shared only where the market-specific contracts remain explicit. Do not pool USD and INR returns or aggregate the two markets into one performance claim.
2. **Market-specific strategies:** Evaluate Tier-1 and Tier-2 independently within each market lane. The same strategy implementation may be reused, but each market has its own versioned parameters, eligible universe, rebalance calendar, data requirements, benchmark, and experiment identity. A US result must not be used to validate an Indian strategy, or vice versa.
3. **Execution:** NetOS's existing internal simulated broker is the mandatory paper-execution path for Tier-1 and Tier-2 in both markets. A market-appropriate external paper platform may be added as a separate comparator only when its account, API, instruments, data entitlements, fill semantics and intended use are verified. For the initial Indian pilot, use the NetOS internal paper broker only; the absence of an Indian external paper platform does not block the Indian internal-paper lane. Maintain separate IDs, fills, cash, positions, cost calculations and ledgers for every execution branch. Neither path uses real capital or a live order endpoint.
4. **External platform selection:** Provider choice is market-specific and is not presumed by this roadmap. Alpaca Paper is a candidate for the US lane, subject to account setup, endpoint isolation, API/terms review, and instrument/data entitlement verification. Its paper-only account documentation says global users can create a paper-only account and that the account is entitled to IEX market data; its paper fills have documented simulation limitations (including no market impact, latency slippage, queue-position effects, regulatory fees or dividends, plus quantity/liquidity and partial-fill assumptions). Record these limitations; do not treat Alpaca paper fills as real-exchange evidence. For India, no external paper platform is approved or required for the initial internal-paper pilot. The NSE Test Market Facility is not assumed to be an ordinary retail paper-trading API; access and member/vendor sponsorship must be verified. If no eligible and authorized Indian paper API is verified, retain the NetOS internal simulator and mark only the Indian external-comparator sub-gate `NOT CONFIGURED`; this does not block the Indian internal-paper pilot. Do not fabricate an adapter or claim dual-platform validation.
5. **Independent market data:** Each market needs a separately qualified market-data source for its intended symbols and frequency. Market data and paper execution are separate provider roles, even when a provider offers both. Record source identity, feed entitlement, venue coverage, timestamps, latency, licensing, storage/retention and derived-use rights. A paper platform's quotes or fills are not automatically the independent outcome dataset. Where outcome data and paper execution come from the same provider, disclose the dependency and use a second independent licensed source for cross-checks where available and permitted. **India provider evidence as of 12 November 2026:** Upstox is the provisional primary candidate: its Analytics Token authenticated; instrument search, full quote, LTP and OHLC calls succeeded for RELIANCE, TCS and INFY; V3 WebSocket authorization/connection and after-hours market-data packet delivery were demonstrated. Active-session tick frequency, depth quality and exact permitted-use rights remain unverified. Groww token generation succeeded but all tested market-data endpoints returned HTTP 403. ICICI Breeze account verification/API testing remains pending.
6. **Immutable prediction records:** Every eligible AI prediction is frozen in an append-only, versioned prediction ledger before its outcome is observable. Corrections are new linked events; historical predictions are never silently edited or deleted. Each prediction belongs to one market lane and carries its market-specific universe, benchmark, currency, instrument mapping, horizon and protocol identity.
7. **Independent outcome verification:** A read-only evaluator scores frozen predictions using independently captured, versioned market observations and a predeclared horizon/benchmark. Simulated broker fills and external paper-platform fills are execution records, not the source of truth for whether a market prediction was correct.
8. **Anti-overfitting:** Prediction horizons, eligible universe, benchmark, primary metrics, exclusions, minimum evidence requirements, and analysis protocol are frozen separately for each market before confirmatory evaluation. All trials and negative results are retained. Confirmatory data cannot be used for tuning and then continue to be labelled untouched.
9. **No AI execution authority:** AI outputs remain research predictions/annotations. They cannot choose Tier-1/Tier-2 trades, modify deterministic order decisions or quantities, bypass risk, or submit orders to either paper execution path.
10. **No vendor or legal approval by implication:** These decisions do not select/approve a data vendor's licence, guarantee market coverage, establish an Indian external paper platform, establish profitability thresholds, or authorize a later live pilot. Any required ADR must be assigned the next available number after inspecting the actual repository; do not assume an ADR number from this roadmap.

## Market-lane architecture and isolation

### A. US equities lane (`US_EQUITIES`)

- Use a dedicated US instrument master, symbols/identifiers, universe version, exchange calendar, US Eastern market-session rules, USD accounting, US benchmark, market-specific strategy configurations, risk configuration, cost assumptions, paper session IDs, and experiment IDs.
- Run Tier-1 and Tier-2 as distinct US paper portfolios through the NetOS internal simulator.
- Evaluate AI predictions as a separate US prediction stream; AI predictions do not feed either paper execution path in Slice 13.
- **Alpaca Paper is the first external-platform candidate**, not a pre-approved integration. Validate a paper-only account, paper endpoint, API credentials, instrument coverage, order semantics, data entitlements, rate limits, terms, and current platform documentation before connecting it. Use dedicated paper credentials and a hard-coded/configuration-allowlisted paper endpoint; live endpoints and live keys must not be present in the Slice 13 execution environment.
- Alpaca's documentation states that a Paper Only account is globally available and is entitled to IEX market data. The same documentation describes simulated fills using current best available market prices/NBBO while also stating that the simulator does not account for market impact, latency slippage, queue position, regulatory fees or dividends, and that order quantities are not checked against NBBO displayed quantities. Preserve the exact feed and fill semantics in the run manifest; IEX data is not the entire US market.
- If Alpaca account creation, API access, terms, data rights, or instrument support cannot be verified for the user's intended use, do not connect it. Keep the adapter contract tested with a mock and report the external US comparator as not configured.

### B. Indian equities lane (`IN_EQUITIES`)

- Use a separate Indian instrument master with exchange-qualified identifiers (NSE/BSE where actually covered), symbol-change and corporate-action mapping, India market calendar/session rules, Asia/Kolkata display, UTC persistence, INR accounting, India-appropriate benchmark, market-specific strategies, risk configuration, cost schedule and experiment/session IDs.
- Run Tier-1 and Tier-2 as distinct Indian paper portfolios through the NetOS internal simulator, using only an appropriately authorized feed for the covered instruments/venues. The internal simulator is the required Indian paper-execution path for the first pilot; no Indian broker order API is needed.
- **Provisional data-provider candidate: Upstox Analytics Token + Market Data Feed V3.** The operator-supplied probe report records 12 successful REST calls (three instrument searches, three full quotes, three LTP requests and three OHLC requests; all HTTP 200) for NSE RELIANCE, TCS and INFY. Instrument keys resolved to `NSE_EQ|INE002A01018`, `NSE_EQ|INE467B01029` and `NSE_EQ|INE009A01021`. A later probe reported successful V3 feed authorization, `full` subscription mode, a 120-second connection and two received frames / 886 raw bytes. The accompanying NDJSON capture contains three repeated after-hours test runs, each showing a market-info frame and a full-feed frame for the subscribed instruments. The market-info payload reports `NSE_EQ` as `CLOSING_END`; this is consistent with the tests having been run after market close. These tests demonstrate REST access, WebSocket authorization/connection and after-hours payload delivery, but they do not measure active-session tick frequency, intraday depth quality, reconnect behaviour or sustained feed freshness. Do not call the live feed operational until these are tested.
- **Groww:** the operator-supplied report records successful daily token generation (HTTP 200) but HTTP 403 for every tested quote, batch LTP, batch OHLC and historical-candle request. Authentication/token generation must not be confused with market-data entitlement. Cause of the 403 is unresolved; do not recommend purchase or treat Groww as qualified until entitlement/support clarifies it.
- **ICICI Breeze:** account verification is pending; no successful API authentication, quote or streaming evidence has been provided.
- Keep the verified/unverified Indian cost-schedule versions distinct. Do not apply the Indian schedule to US instruments or infer that V2 resolves brokerage, BSE or GST-base gaps. A later generic cost-engine prerequisite is specified in Slice 13C.
- An Indian external paper platform may be integrated only as an optional comparator after verifying its actual API, account eligibility, supported instruments, paper-only environment, order/fill semantics, data source, current terms, automated/simulated-use permission, storage rights and operational reliability. An ordinary website simulator or browser-scraping wrapper does not qualify.
- The NSE Test Market Facility is not assumed to be a general personal paper-trading API. Its published description is a facility for exchange members/vendors testing software; any access would require confirming the applicable member/vendor sponsorship and permitted scope.
- If no suitable authorized Indian external paper platform is available, the internal simulator can still run against an authorized Indian market-data feed. Mark only the Indian external-comparator sub-gate `NOT CONFIGURED`; this does not block the Indian internal-paper pilot.

### C. Cross-market separation rules

- Never mix USD and INR cash, positions, costs, returns, order quantities, or portfolio values.
- Never reuse an exchange calendar, timezone rule, instrument identifier, cost schedule or benchmark from one market in the other.
- Keep separate portfolio IDs, session IDs, market-data manifests, strategy/config hashes, prediction protocols, paper-platform accounts, execution ledgers and reports.
- If a shared AI provider/model is used, record its version and input data per market; score its predictions separately by market and do not pool results to create a favourable aggregate.
- A combined dashboard/evidence index may link the two market reports, but it must not publish one combined return or imply cross-market validation.
- A market lane may be `ENGINEERING_ONLY`, `LIVE_DATA_SHADOW`, `INTERNAL_PAPER`, `DUAL_PAPER_COMPARATOR`, `PARTIALLY_CONFIGURED`, or `BLOCKED`. These labels must describe actual verified capabilities, not intentions.

## Features and scope

1. Paper session lifecycle per market: configure, preflight, start, pause, resume, stop, recover, close, and generate a report.
2. Explicit `PAPER` environment indicator and strict configuration isolation from live endpoints and credentials. Add market identity (`US_EQUITIES` or `IN_EQUITIES`) to every session and execution artifact.
3. Live-data shadow adapters preserve source identity, market, event time, publication time where applicable, availability/receive time, ingestion time, sequence/cursor where available, freshness, missing-data state, market session, revision/correction status, feed entitlement, and source limitations.
4. **Market-data source gate per market:** identify and verify a source suitable for the intended universe, venues, symbols and real-time/near-real-time use. Record provider, data plan/feed, instrument coverage, venue coverage, timestamps and latency, data rights/licence/terms, redistribution/storage/derived-use restrictions, corporate-action/symbol-change handling, outage behavior, cost, and limitations. Do not scrape websites or infer permission from public visibility. If no suitable authorized source is configured for a market, allow synthetic/replay engineering tests but do not claim that market's live-data-shadow gate has passed.
5. **Optional external paper-platform comparator gate:** implement a narrow paper-only execution adapter contract only for a market where an eligible provider is actually selected. Verify API support, account eligibility, supported instruments/order types, paper endpoint, credentials, rate limits, order/event semantics, fill rules, platform data source, usage rights and limitations. External paper platforms are comparators, not system-of-record authorities. The Indian internal-paper pilot does not depend on an Indian external comparator. No browser automation, reverse-engineered endpoints, or live endpoints. A mock adapter proves the interface only; it is not evidence of a functioning external paper platform.
6. Reuse the existing Tier-1 and Tier-2 implementations, FeatureSnapshot pipeline, RR-1..RR-9, sizing, cost model where market-applicable, order state machine, NetOS simulated broker, journal, portfolio accounting, and reconciliation paths. Do not create a weaker parallel risk or execution path.
7. Run Tier-1 and Tier-2 as separate paper portfolios for each market, or separately identified strategy sessions, with market-specific pinned configuration, universe, calendar, currency, benchmark, data source, cost schedule, and simulation assumptions. Comparisons must use matched eligible windows and disclose differences.
8. **Optional dual-execution comparison:** after the normal NetOS deterministic risk and sizing path approves an order intent, route it to the NetOS internal simulator. Only where a verified external paper adapter is configured for that market may an equivalent paper order be mirrored to the external platform. Each configured branch has independent order IDs/correlation IDs, lifecycle events, fills, cash, positions, costs, reconciliation and reporting. Unsupported instruments/orders, API errors, external rejections and missing events are recorded; they must not silently disappear or change the internal simulator's ledger. No external platform response can override NetOS risk or change the approved order intent. The initial Indian pilot requires the internal branch only.
9. AI predictions run independently in shadow mode. They must not feed the deterministic strategy or either paper order path. The AI stream and deterministic strategy streams must be separately identifiable in the journal and reports.
10. Implement an append-only prediction ledger. Every prediction must be committed before its evaluation outcome is available and preserve at minimum:
    - prediction ID, event/correlation ID, market lane, instrument identifier, eligible-universe version, and session/run ID;
    - prediction creation time, input availability time, recording/commit time, valid-from/valid-until time, and target horizon;
    - direction/class or other explicitly typed forecast, forecast target/metric, and confidence only where its semantics are defined;
    - market-specific benchmark, currency, exchange calendar/session and outcome definition fixed for that prediction;
    - immutable input FeatureSnapshot/data-snapshot IDs and hashes;
    - source disclosure/market-event IDs and verifiable evidence references used by the model;
    - provider, requested model, provider-returned model/version, prompt/template version, schema version, and configuration hash;
    - status such as valid, `NO_SIGNAL`, `UNKNOWN`, rejected, unavailable, or failed, with reason;
    - protocol/experiment ID and evidence class.
11. Enforce append-only/tamper-evident behavior using the repository's persistence and journal conventions. Use stable IDs, canonical serialization, and content hashes or a hash chain where appropriate. Corrections, invalidations, and late-arriving information are additional linked records, not rewrites. Do not call a database record immutable unless permissions/storage semantics actually prevent updates or the tamper-evidence check detects them.
12. Keep prediction generation and prediction evaluation separate. The evaluator is read-only with respect to prediction records and source market data; it cannot alter predictions, prompts, model settings, strategy configuration, outcomes, or execution state. The evaluator must not import provider/network/execution code unless the existing architecture explicitly permits it; preserve research/execution isolation and import-graph rules.
13. **Independent outcome verification:** after a prediction's predeclared horizon matures, obtain the required outcome observations from a separately captured, versioned market-data record/store for the same market. Verify instrument mapping, timestamp/availability, corporate actions, missing observations, exchange-session alignment, currency, and benchmark. Where practical and licensed, cross-check critical outcome prices against a second independent source. If independent verification is unavailable, label the result accordingly and do not present it as independently verified.
14. Keep three outcome concepts distinct:
    - **Prediction outcome:** whether the frozen AI forecast was directionally/statistically informative relative to its declared market-specific benchmark and horizon, scored from market observations.
    - **Internal paper portfolio outcome:** Tier-1/Tier-2 returns and risk after the NetOS simulator's fill assumptions and applicable market-specific costs.
    - **External paper platform outcome:** the external platform's recorded order/fill/portfolio result, under its own execution and data assumptions.
    Never use an internal or external simulated fill as proof that an AI market prediction was correct. Never infer tradable profitability from directional accuracy alone. Do not directly compare platform P&L without documenting differences in feed, fill, fee, currency and portfolio-calculation assumptions.
15. Persist decisions, no-trades, vetoes, data events, immutable predictions, prediction evaluations, internal simulated orders/fills, external paper orders/fills where configured, ledger snapshots, costs, metrics, errors, and platform sync/reconciliation events with linked IDs and hashes.
16. Support restart/recovery without dropped or duplicated market events, prediction records, mirrored paper orders, fills, evaluations, or ledger effects. External submissions with unknown outcomes must be resolved by the external platform's documented read-back/reconciliation semantics before any retry; never blindly submit a duplicate.
17. Simulate internal order latency, partial fills, rejects, slippage, and fees with versioned/disclosed assumptions. Use conservative execution assumptions and expose limitations; do not imply that internal simulation reproduces actual market microstructure.
18. Produce separate reports for each market and execution branch: US internal Tier-1, US internal Tier-2, US external paper results only where configured; Indian internal Tier-1 and Indian internal Tier-2; Indian external paper results only if a separately authorized comparator is added later; plus separate AI prediction-evaluation reports for each market. A combined evidence index may link these artifacts but must not blend their performance metrics.
19. Extend the Operator Console with market selector, market-specific sessions, source/freshness/coverage, deterministic decisions and orders, AI predictions and matured outcomes, internal-vs-external order/fill comparisons, health, warnings, and provenance. The UI remains read-only.
20. Define operator-controlled stop behavior per session and market. A paper stop must not claim to cancel or undo fills already simulated or accepted by an external paper platform.
21. Before a formal confirmatory paper/prediction evaluation begins, freeze its protocol separately per market and strategy: date window, universe, prediction horizon(s), benchmark, primary and secondary metrics, exclusions, minimum duration/coverage/sample requirements, statistical method, trial accounting, and decision criteria. This roadmap does not invent arbitrary numbers. Engineering smoke tests may use synthetic fixtures but cannot satisfy live-data or confirmatory evidence gates.

## Staged Slice 13 delivery plan (13A–13F)

The parent Slice 13 remains the overall multi-market outcome. The stages below are a delivery decomposition, not six independent claims of completion. The implementer must inspect existing requirements, ADRs and slice-status records before assigning formal stage IDs or changing authoritative requirements. Keep these stage labels unless repository conventions require a documented reconciliation. The change making the Indian internal paper broker the required first-pilot executor, while making an Indian external paper comparator optional, must be reconciled against the existing approved ADRs. If an existing ADR requires an Indian external paper platform, do not silently overwrite it: prepare and approve the appropriate ADR amendment before implementation.

| Stage | Name | Scope | Exit evidence |
|---|---|---|---|
| **13A** | Indian Market-Data Provider Qualification & Roadmap Freeze | Inspect existing repository/roadmap; classify Groww, Upstox and ICICI evidence; review permitted-use terms; fix provider-probe result aggregation/redaction if needed; freeze provider decision and downstream scope. | **PARTIALLY COMPLETE:** qualification records and probe changes committed. Active-session quality and written use-rights remain outstanding; the provider is not operationally qualified. See `docs/provider-qualification/`. |
| **13B** | Generic Multi-Provider Market-Data Infrastructure | Define provider-neutral adapter contracts and canonical market-observation schema; preserve raw payloads, source/receive timestamps, instrument identity and provenance; data-quality/staleness/reconnect handling; capture/replay. | **PARTIALLY COMPLETE:** offline implementation and tests committed. Real active-session validation, source semantics, calibrated thresholds and 13A rights remain open. Building an adapter does not qualify a provider. |
| **13C** | Jurisdiction-Neutral Costs & Indian Internal Paper Broker | Generalise the existing cost-component model across jurisdictions without altering India V1/V2 historical results; implement Indian internal paper execution using virtual INR. | **IN REVIEW, prototype committed:** neutral costs and tick-broker prototype exist. Audit execution defects, calibration, full runner integration and fresh-process recovery remain open. Historical cost schedules stay unchanged; no operational readiness claim. |
| **13D** | NetOS Market & Paper-Trading Dashboard | Extend the existing console with Indian market charting, watchlists, provider/data health, AI and deterministic signals, paper orders/fills, portfolio, costs, P&L and decision replay. Use a charting library such as TradingView Lightweight Charts with NetOS's own authorized feed. | Read-only UI; dashboard uses canonical NetOS APIs; no scraping or use of TradingView-hosted data for AI/automated decisions; UI totals reconcile to journals and portfolio records. |
| **13E** | Indian Live-Data Shadow & Paper Pilot | Operate the selected authorized Indian data feed during market sessions; run internal Tier-1/Tier-2 paper portfolios; freeze prediction records; evaluate outcomes; monitor feed and execution quality. | Predeclared pilot protocol, active-session data-quality evidence, immutable decision/order/fill records, cost-adjusted results and limitations. A one-month pilot is operational evidence, not proof of future profitability. |
| **13F** | US/India Dual-Market Completion & External Comparator | Complete the independent US lane and its data qualification; evaluate Alpaca Paper as an optional US external comparator; retain India internal paper execution; add any market-specific external comparator only after separate approval. | Separate market configs, source rights, data/portfolio/evaluation reports and isolation tests. No pooled INR/USD metrics; external comparator status separately reported. |

### 13A provider evidence snapshot — 12 November 2026

This is evidence supplied by the operator's probe reports and raw WebSocket capture. It is not a legal approval, an active-session performance test, or proof that a production adapter exists.

**Upstox — provisional primary Indian market-data candidate**

- Authentication: the read-only Analytics Token was accepted by the tested endpoints.
- Instrument resolution: exact NSE equity matches were resolved for RELIANCE (`NSE_EQ|INE002A01018`), TCS (`NSE_EQ|INE467B01029`) and INFY (`NSE_EQ|INE009A01021`).
- REST: 12/12 tested calls returned HTTP 200: three instrument searches, three full quotes, three LTP calls and three daily OHLC calls.
- Observed full-quote fields include LTP, OHLC, volume, average price, OI fields, net change, total buy/sell quantities, five-level bid/ask structures, circuit limits, previous close, year high/low, last-trade time and market/imbalance metadata. Empty depth levels must remain explicitly empty; do not infer liquidity from them.
- WebSocket: V3 feed authorization returned HTTP 200; the probe reported a successful connection in `full` mode for the three instrument keys, for 120 seconds, with two frames and 886 raw bytes in the reported run.
- Raw capture: the accompanying NDJSON file contains six records across three repeated test runs. Each run contains a market-info frame and a full-feed payload covering RELIANCE, TCS and INFY. The market-info payload identifies `NSE_EQ` as `CLOSING_END`; feed payloads include `ltpc`, `marketLevel.bidAskQuote`, daily and `I1` OHLC, volume, average traded price and other fields. The decoder also preserves unknown Protobuf fields and raw frame bytes.
- Test timing: the captures were received after the NSE cash-equity session had closed (approximately 18:38–18:43 IST on 12 November 2026). The repeated values and closing market state are therefore consistent with an after-hours test. This is not evidence of a failed WebSocket connection. It also does not establish active-session update frequency, depth quality, freshness under load, reconnect behaviour or sustained reliability.
- Current classification: `REST_DATA_OK`, `WEBSOCKET_CONNECTED`, `AFTER_HOURS_FEED_PAYLOAD_OBSERVED`, `ACTIVE_SESSION_QUALITY_PENDING`, `USE_RIGHTS_PENDING`; overall `PROVISIONAL_PRIMARY_CANDIDATE`, not operational.
- Before active paper operation, run an active-session capture and measure tick/message frequency, event/receive timestamp differences, duplicate/gap behaviour, populated depth, disconnect/reconnect and stale-feed handling.

**Groww — not qualified**

- The probe successfully generated a daily access token (HTTP 200; active token indicated in response).
- Every tested market-data call returned HTTP 403: three per-symbol quote requests, batch LTP, batch OHLC and two historical candle requests.
- The probe's top-level `SUCCESS` status was misleading because it reflected token generation, not usable market-data access. Provider status aggregation must distinguish authentication from data access.
- Current classification: `AUTHENTICATION_OK`, `REST_DATA_BLOCKED`, cause unresolved, `NOT_QUALIFIED`. Confirm API subscription/entitlement or obtain provider support explanation before considering any paid plan. Do not purchase based on this result alone.

**ICICI Breeze — pending**

- The user has opened an account; account verification was reported as pending at the time of this revision.
- No Breeze authentication, REST data or streaming response has been tested or supplied.
- Current classification: `ACCOUNT_VERIFICATION_PENDING`, `NOT_TESTED`.

**Cross-provider rights and suitability gate**

- Technical API access is distinct from permission to use data for AI-assisted automated analysis, internal paper trading, local retention, private dashboard display and later performance evaluation.
- Obtain/review current official provider/API terms and any applicable exchange data-use terms. Where the intended use is ambiguous, request written provider confirmation for the precise private, single-user, no-order-submission use case.
- Do not store or publish tokens, one-time WebSocket authorization URLs, session cookies or raw credentials. Redact `authorizedRedirectUri`, `authorized_redirect_uri`, authorization headers and any token-bearing values from diagnostic outputs.
- No provider becomes `QUALIFIED_FOR_PRIVATE_PAPER_RESEARCH` until technical gates and permitted-use gates are both met.

## Prediction fact-checking and evaluation contract

For every AI prediction, preserve evidence references for factual claims separately from the forecast itself. A factual statement (for example, that a company disclosed an order) must be traceable to its original source record and timestamp. An inference (for example, that the disclosure may improve future revenue) must be labelled as an inference/hypothesis, not as a verified fact. Unsupported claims must be marked unknown or unsupported, not silently accepted.

At the predeclared horizon, calculate the actual outcome from the independent outcome dataset for the same market. The protocol must specify the reference-price rule, market-session handling, corporate-action treatment, currency, benchmark, return calculation, and treatment of missing/invalid observations before the prediction is scored. A prediction that cannot be verified remains unscored with an explicit reason; it must not be dropped from coverage reporting.

Report prediction quality separately from internal and external paper portfolio performance. Depending on the declared forecast type and sufficient sample size, supported measures may include directional hit rate, benchmark-relative return at horizon, rank/information coefficient, calibration, Brier/log loss for probabilistic forecasts, and confidence intervals. Do not claim confidence calibration unless the output is a defined probability and calibration is tested. Do not report statistical significance when assumptions or sample size do not support it.

## Anti-overfitting and evidence safeguards

1. Maintain separate `EXPLORATORY`, `VALIDATION`, and `CONFIRMATORY` evaluation designations independently for US and Indian lanes.
2. Freeze confirmatory protocol and configuration before the confirmatory period is evaluated. Record protocol/config hashes and freeze timestamps.
3. Record every attempted model, prompt, threshold, universe, horizon, feature, and strategy variant, including failed and abandoned trials. Never report only the best variants.
4. Do not tune model prompts, confidence thresholds, horizons, instruments, benchmarks, or scoring rules on confirmatory outcomes and continue to call the same data untouched.
5. Track holdout exposure and reuse independently per market. Once confirmatory outcomes have been inspected to make a design change, mark that holdout as exposed for the changed design.
6. Use chronological evaluation and availability-time controls. Prevent future data, later revisions, future disclosures, and delayed ingestion from influencing earlier predictions.
7. Use multiple-testing controls and uncertainty estimates appropriate to the design and sample. Block bootstrap or other methods must state assumptions and limitations. Insufficient samples must produce `INSUFFICIENT_SAMPLE` or an equivalent explicit status, not a favourable inference.
8. Keep coverage denominators visible per market and execution branch: eligible opportunities, generated predictions, `NO_SIGNAL`, invalid/rejected outputs, late/unavailable data, unscored predictions, matured scored predictions, mirrored external orders, platform rejections, and platform events not reconciled.
9. Preserve all adverse outcomes, missing predictions, provider outages, exclusions, external-platform failures, and evaluation failures in the reports.
10. The evaluator must be deterministic for the same frozen records/protocol and must have no write permission to source prediction records.
11. Synthetic fixtures are for software tests only. They must be clearly labelled and cannot support market-alpha, paper-profitability, or confirmatory claims.
12. No positive result automatically promotes AI, changes deterministic trading behavior, enables a broker, or authorizes live use.
13. Do not select US or India as the headline market after observing results. Report both approved market lanes, including incomplete/negative outcomes.

## Required sandbox tests

- Session lifecycle and illegal transitions for both market identities.
- A configured internal paper session resolves only to the NetOS simulated broker; no configuration or dependency path can instantiate/call a live broker adapter or live endpoint.
- External paper adapter accepts only a dedicated paper endpoint/credential profile; live endpoint, live key, or ambiguous environment configuration fails closed.
- US and Indian market configurations cannot cross-use currency, calendar, symbol mapping, benchmark, cost schedule, market data source, or portfolio ledger.
- Live-data adapters preserve source, market, event, publication, availability, receive/ingestion timestamps, sequence/cursor, freshness, revisions, feed entitlement, and gaps where supplied.
- Missing, stale, duplicate, out-of-order, malformed, unsupported, revised, and too-late data block/degrade according to documented policy.
- Market-data source configuration fails closed when permissions, source identity, timestamp semantics, venue/instrument coverage, or required rights are missing. Synthetic/replay tests cannot be labelled live-data sessions.
- External paper platform configuration fails closed when API support, account eligibility, paper endpoint, terms, supported instruments, or order semantics are unverified.
- US candidate external platform connector is tested with a mock and, if account access is available, with a paper-only account. Record whether actual authenticated external-paper integration was tested; a mock is not platform integration evidence.
- Indian external paper comparator is either tested against an eligible/authorized paper API or explicitly reported as `NOT CONFIGURED`/`BLOCKED`; never claim it passed based on the internal simulator.
- A full synthetic engineering session creates linked journal records and correct UI views for both market lanes.
- Authorized live-data sessions capture contemporaneous events without submitting live orders.
- Tier-1 and Tier-2 operate through the existing deterministic risk/sizing path and remain separate per market and per execution branch.
- AI prediction generation does not change Tier-1/Tier-2 candidate decisions, risk verdicts, quantities, or internal/external paper orders.
- Every prediction is committed before its outcome is available and retains stable IDs, market, input snapshot hashes, timestamps, model/provider/prompt/schema versions, evidence references, and protocol hash.
- An attempt to update/delete a committed prediction is rejected or detected by the tamper-evidence mechanism; a correction creates a linked new event.
- Evaluator can read but cannot mutate prediction records, source outcomes, prompts, strategy configuration, or execution state.
- A prediction cannot be scored before its declared horizon matures.
- Future data, late disclosures, revised records unavailable at prediction time, and future-derived features are rejected from the prediction's input set.
- Independent outcome datasets are traceable to source/version. Internal or external simulated fills cannot be substituted for market-outcome verification.
- Hand-calculated fixtures verify market-specific reference prices, horizon returns, benchmark-relative outcomes, currencies, calendars, and missing/out-of-session cases.
- Unsupported factual claims are marked unsupported/unknown; sourced claims link to their source record and timestamp.
- Coverage reports include invalid, missing, `NO_SIGNAL`, failed, unavailable, unscored, and matured predictions for each market.
- Multiple trials, failed trials, exposed holdouts, and changed protocols remain recorded; confirmatory protocol/config drift is rejected.
- Statistical methods report insufficient sample states honestly and do not manufacture p-values or significance claims.
- Partial fills, rejection, unknown outcome, restart, and reconciliation mismatch behave as specified in Slice 7 for internal and external paper branches.
- Entry/exit costs reconcile with the correct market-specific cost model and portfolio ledger calculations.
- Fixed seed/dataset/config yields reproducible internal simulated execution within defined tolerance.
- Mirrored external orders preserve the same approved intent while retaining separate external identifiers and platform-specific outcomes.
- External API timeout after acceptance is read back/reconciled before retry; duplicate external paper orders are not blindly submitted.
- Session recovery does not duplicate market events, predictions, internal/external orders, fills, evaluation records, or portfolio effects.
- Stop prevents new paper decisions/submissions as specified without falsifying prior state or external paper-platform status.
- Exported market-specific paper portfolio and prediction evaluation reports can be recomputed from frozen source/journal/ledger records.
- Console shows the correct market, environment/evidence label, internal/external execution branch, prediction-vs-outcome state, data quality, and unresolved warnings; UI remains read-only.

## Acceptance gate

A pre-registered US live-data shadow lane and an Indian-equity live-data shadow lane consume verified, authorized, market-appropriate external data sources. Tier-1 and Tier-2 operate as independent market-specific paper portfolios through the existing deterministic risk and NetOS simulated-execution pipeline. AI predictions are independently frozen and scored only after their declared horizons using independently captured market observations. Where an authorized external paper platform is available for the market, equivalent approved paper orders are mirrored and reconciled as a separate execution comparator. All predictions, exclusions, data gaps, internal orders/fills, external paper orders/fills, and ledger effects are traceable. Anti-overfitting controls preserve genuinely untouched confirmatory evaluation per market. No real orders or capital are used.

The acceptance status must be reported **per market and per execution branch**. If an authorized market-data source is missing for a market, that market's live-data-shadow gate is not complete. The Indian internal-paper lane may pass its paper-execution gate with the NetOS internal simulator and an appropriately authorized Indian data feed; an Indian external paper platform is not a prerequisite. If an external paper platform is not available/authorized, only that market's external-comparator sub-gate remains `NOT CONFIGURED` / incomplete. Engineering interfaces and synthetic/replay tests may be complete while the overall Slice 13 status remains `PARTIALLY COMPLETE` or `BLOCKED`.

Paper success is not live approval or proof of profit. Prediction accuracy is not equivalent to tradable profitability. Internal and external paper portfolio results are conditional on their declared data, fill, fee and cost assumptions. US evidence does not establish Indian-market performance.

## Explicitly out of scope

- No production/live broker adapter, live order endpoint, live credentials, real order submission, or real capital.
- No use of Investopedia or another browser-based simulator as NetOS's execution engine.
- No scraping, browser automation, reverse engineering, or unauthorized API/data collection from TradingView, Investopedia, exchange websites, or other providers.
- No use of TradingView platform data for automated strategy/AI decisions unless a separately documented licence explicitly permits the exact use; chart UI integration does not itself grant data rights.
- No AI influence on deterministic Tier-1/Tier-2 trade selection, final quantity, risk, or internal/external paper order submission in this slice.
- No automatic AI promotion or self-modification.
- No choosing a market-data provider or claiming rights without verification.
- No replacing independent market outcomes with internally generated prices, synthetic outcomes, or simulated fills.
- No deleting failed predictions or selecting only successful predictions for reporting.
- No selecting the best-looking horizon, benchmark, universe, metric, or period after observing confirmatory outcomes.
- No claim of profitability based on synthetic data, directional hit rate alone, one paper session, or one market's results applied to the other.
- No treating paper success as live approval.

## Deliverables

- Persistent multi-market live-data shadow/paper session harness.
- Separate US and Indian market configuration, universe, calendars, currencies, strategy parameters, cost schedules, benchmarks, session IDs, experiment IDs and reports.
- Verified market-data adapter contract and per-market source feasibility/rights record; if a provider is not authorized, a documented blocker and tested adapter interface.
- Internal NetOS simulated-broker execution for Tier-1 and Tier-2 in both markets.
- Paper-only external execution adapter contract and US candidate integration (subject to verified Alpaca account/API/terms/data-entitlement checks). An Indian external paper adapter is optional and only added if an eligible, authorized platform is verified; the initial Indian pilot uses the NetOS internal paper broker.
- Separate internal-vs-external execution reports with fill, price, rejection, latency, fee and reconciliation differences; no conflation of platform P&L.
- Append-only/tamper-evident AI prediction ledger and market-specific schemas/protocol references.
- Read-only independent prediction outcome evaluator and versioned evaluation protocol per market.
- Anti-overfitting, trial-accounting, holdout-exposure, cross-market isolation and coverage controls.
- Separate deterministic paper portfolio reports and AI prediction reports for US and India.
- Operator Console extensions for market/session selection, data health, predictions, outcomes, internal/external orders/fills and reconciliation.
- Recovery, API isolation, licensing/configuration and end-to-end tests.
- Updated implementation log, slice status, design documentation, and ADR(s) where required.
- Tested complete repository archive where possible.

## Provider research notes for Slice 13 planning (not approvals)

The following are feasibility references, not a decision that a provider is authorized for NetOS. Re-check current documentation, account eligibility, fees and terms immediately before integration:

- **Alpaca Paper (US candidate):** [Paper Trading documentation](https://docs.alpaca.markets/us/docs/paper-trading), accessed 10 November 2026. The documentation states paper-only accounts are available globally and are limited to IEX market data. It describes material simulator limitations including market impact, latency slippage, queue position, regulatory fees, dividends, displayed-liquidity checks and partial-fill assumptions. Use only a dedicated paper-only account and documented paper endpoint if eligibility and terms are verified.
- **Alpaca market-data plans:** [Market Data API documentation](https://docs.alpaca.markets/us/v1.4.2/docs/about-market-data-api), accessed 10 November 2026. Basic equity real-time coverage is IEX; the higher subscription provides broader US market coverage. Verify current plan details and exact feed entitlement for the account.
- **NSE test/simulated facility (India context):** [NSE Test & Simulated Market Facility](https://www.nseindia.com/static/trade/platform-services-test-and-simulated-market-facility), accessed 10 November 2026. The page describes a member/vendor software-testing facility; this is not evidence of general retail access to a personal paper-trading API.
- **Investopedia wrapper:** [kirkthaker/investopedia-trading-api](https://github.com/kirkthaker/investopedia-trading-api), inspected 10 November 2026. This is an unofficial browser/HTML automation wrapper with old code and documented login/quote failures. It is not an approved integration or market-data source.
- **TradingView terms and charting:** [TradingView Terms of Use](https://www.tradingview.com/policies/), accessed 10 November 2026. Do not scrape or use TradingView-hosted/platform data for algorithmic decision-making absent explicit rights for the exact use. A charting library such as [Lightweight Charts](https://www.tradingview.com/lightweight-charts/) can render charts from NetOS's own canonical, separately authorized datafeed; the library does not confer access or rights to TradingView market data.

---

# Slice 14 — Broker Adapter & Non-Production Integration

**Dependency:** The paper path is stable. Slice 13's paper-only external comparators (if configured) are not live broker integration and do not authorize live endpoints. Before implementation, verify broker access, API/contract terms, account eligibility, exchange permissions, and the current applicable Indian regulatory path.  
**Main achievement:** Broker-specific behavior is isolated behind a tested replaceable adapter, without enabling live order placement.

## Features and scope

1. Define adapter contracts for metadata/session state, order submission/status/cancel, fills, positions, cash/margins where available, and reconciliation.
2. Keep vendor SDKs and vendor-specific schemas outside strategy/risk code.
3. Verify idempotency guarantees, client order IDs, rate limits, retries, status/event semantics, timestamps, and documented errors from authoritative sources or an approved test environment.
4. Maintain a broker feasibility dossier: exact broker/product/account assumptions, fees, market access, API limitations, outages, order-type behavior, and sources/date checked. Unknowns remain unknown.
5. Prefer an official broker sandbox where it actually exists and is available. Otherwise use a contract-faithful mock and state that real broker interoperability remains unverified.
6. Centralize credentials and redact them from all outputs.
7. Handle auth/session expiry, throttling, outages, malformed responses, duplicate/late events, and unknown submit outcomes.
8. Establish broker order state by status read-back/reconciliation, not merely a successful HTTP response.
9. Enforce hard separation among mock, sandbox, and live endpoints. Live endpoints remain disabled here.
10. Link all adapter events into the journal, state machine, health metrics, and console.

## Required sandbox tests

- Contract tests for every adapter method using a local mock.
- Response-schema and error-taxonomy tests for all documented outcomes.
- Duplicate submission, unknown outcome, repeated/late event, cancel/fill race, partial fill, and mismatch tests.
- Missing/expired credentials, insufficient permission, rate limiting, connection reset, timeout, and malformed-response tests.
- Redaction tests across requests, responses, logs, and exceptions.
- Configuration tests prove mock/sandbox cannot accidentally resolve live endpoints; live mode is denied by default.
- Contract suite runs without a real account or order. If an official sandbox is available, separately report the exact environment/operations tested.
- Supported broker cash, order, fill, cost, and quantity fields reconcile to internal state.
- Adapter methods cannot bypass risk approval or sizing boundaries.
- Adapter lifecycle events are queryable in the journal and visible in the console.

## Acceptance gate

An adapter is contract-tested against a mock and, if genuinely available, an identified official non-production sandbox. Every unverified semantic/contractual/regulatory item is documented. Slice 14 never enables live order routes.

## Explicitly out of scope

- Treating API access as regulatory approval.
- Relying on undocumented endpoints without explicit risk recording.
- Calling a mock test an official sandbox test.
- Using personal capital to debug uncertain broker semantics.

---

# Slice 15 — Operational Safety, Security & Recovery

**Dependency:** Stable paper operation and adapter boundary exist.  
**Main achievement:** NetOS can be monitored, stopped, recovered, and audited during operational failures.

## Features and scope

1. Monitor process/service health, data freshness, decision-loop latency, adapter state, journal persistence, reconciliation, event backlog, resource usage, and run status.
2. Define alerts with severity, cause, timestamps, correlation IDs, and runbook links. Separate warning, blocking, and emergency conditions.
3. Implement deterministic stop/kill behavior that blocks new risk-increasing activity and defines which outstanding states require broker-side verification. Do not promise that kill reverses accepted orders.
4. Run startup preflight: code/config version, environment, market session, required data freshness, risk config, journal storage, reconciliation health, and credential validity if applicable.
5. Persist in-flight/uncertain order state across graceful shutdowns, crashes, and restarts.
6. Define backup/restore for journal, configs, and experiment artifacts; test a restore, not just backup creation.
7. Apply secrets management, least privilege, dependency pinning/scanning, safe errors, restricted network access, and a documented patch routine appropriate to the repository.
8. Persist timestamps in UTC; present market-local session time and warn on clock skew where it matters.
9. Handle disk full, journal unavailable, queue backpressure, resource exhaustion, provider outage, and unexpected event volume with explicit fail-closed behavior.
10. Provide operator runbooks for stale data, reconciliation mismatch, adapter outage, unknown order, corruption, restart failure, kill, and restore.
11. Mark deployment/config artifacts with environment and reject accidental production credentials/endpoints.

## Required sandbox tests

- Inject data adapter outage, journal-store outage, network timeout, throttling, clock skew, corrupted config, and process termination; test disk-full where feasible.
- Trigger and clear each defined alert class; ensure alerts include useful context and no secrets.
- Stop blocks new submissions without erasing portfolio state or pretending accepted orders disappeared.
- Restart recovers open/uncertain orders, fills, cash, and positions without duplicate effects.
- Restore into a clean location and verify record counts/hashes/configs as expected.
- Missing/wrong-environment configuration blocks startup.
- Stale required data and unresolved reconciliation block risk-increasing activity.
- Access boundary, secret redaction, security/dependency checks, and accidental-live-endpoint guards pass.
- Long synthetic run records duration/event volume and checks memory, journal growth/rotation/retention, and processing stability.
- Every alert maps to a current runbook.

## Acceptance gate

Failure tests prove fail-closed behavior, the stop mechanism works, restart preserves ledger correctness, alerts map to usable runbooks, and at least one restore drill succeeds. No live capital is authorized by this slice.

---

# Slice 16 — Live-Readiness Evidence Gate

**Purpose:** A formal evidence-based go/no-go review—not a way to shortcut engineering or legal review.  
**Dependency:** Slices 7–15 pass their respective acceptance gates.  
**Main achievement:** A reviewer can prove whether all prerequisites for a restricted live pilot are satisfied, or identify why live mode remains blocked.

## Required evidence dossier

1. **Regulatory and contractual:** current requirements relevant to the exact account/automation, broker terms, account eligibility, API/exchange rules, and approvals. Record authoritative sources, date, scope, conclusion, owner, and unresolved points. Seek qualified advice where appropriate; this document is not legal advice.
2. **Broker:** specific broker/product/account; supported order types; idempotency/order-state semantics; data rights; rate limits; fees; outages; corporate actions; official source references.
3. **Market data:** source and terms; timestamps/availability; symbol/corporate-action behavior; missing data policy; adjustment semantics; unresolved limitations.
4. **Research:** predeclared evaluation plan; complete trial history; out-of-sample/walk-forward results; entry and exit costs; uncertainty/regime results; benchmarks; and limitations. Independently reproduce key results where feasible.
5. **Paper evidence:** duration, coverage, event/trade sample, latency, outages, costs, drawdown, order/reconciliation incidents, and stability against thresholds selected before the observation period.
6. **Risk:** explicit approved exposure/position/concentration limits, drawdown response, eligible universe/products/order types, session rules, sizing constraints, and removed-instrument policy. Defaults/examples are not approval.
7. **Operations:** tested stop, monitoring/alerts, incident ownership, backup/restore, recovery drills, access controls, secrets, and rollback procedure.
8. **AI boundary:** permitted role, data/model terms, model/version controls, outage behavior, schema validation, untrusted-input handling, and proof AI cannot change quantity, risk, or execute.
9. **Console/operator:** environment labeling, end-to-end decision inspection, unresolved-state visibility, access control, and artifact traceability.
10. **Capital/loss limits:** explicitly authorized pilot budget and loss/stop boundaries; this roadmap does not choose the amount.
11. **Review record:** `GO`, `NO-GO`, or `GO WITH EXPLICIT LIMITS`, approver/reviewer roles, evidence references/hashes, expiry/review date, limitations, and follow-ups.

## Required sandbox/review tests

- A gate cannot return `GO` if mandatory evidence is missing, stale, unsigned where needed, or contradictory.
- Actual risk config/version must match the approved one; any mismatch blocks the gate.
- Unverified data, broker, or cost gaps remain visible and block when material to the intended scope.
- Demonstrate synthetic-to-paper traceability through the full chain.
- Reviewer can reproduce a sample report from frozen artifacts.
- Kill, recovery, reconciliation, alert, and restore drills have recorded results.
- Negative test proves `NO-GO` cannot enable live configuration.
- Approval expiry/material-change rules force re-review after relevant broker, law, data, code, model, strategy, or config changes.
- All unresolved risks remain explicit; passing unit tests alone never yields a go decision.

## Acceptance gate

A dated review package exists. Any materially unresolved legal/contractual, data, broker, research, risk, or operational blocker results in `NO-GO`. A completed technical test suite alone is not sufficient.

## Explicitly out of scope

- Automatic live activation.
- Invented legal conclusions.
- Unapproved risk or capital thresholds.
- Hiding blockers in a single aggregate score.

---

# Slice 17 — Restricted Live Pilot (Conditional)

**Entry requirement:** A current Slice 16 `GO` or `GO WITH EXPLICIT LIMITS` applies to the exact software/configuration, and the user explicitly authorizes this pilot. Otherwise remain in paper mode.  
**Main achievement:** A narrow, human-authorized real-capital trial validates production mechanics under approved limits. It does not establish readiness for unrestricted autonomy.

## Features and scope

1. Separate live environment, credentials, storage, and monitoring with an unmistakable `LIVE` label.
2. Explicit allow-list of instruments, strategy/config versions, order types, sessions, exposure/capital caps, and order size, all tied to the approval record.
3. Default-deny startup: absent/expired approval, changed hashes, unknown broker state, stale required data, unresolved reconciliation, or failed preflight means no live trading.
4. Human-authorized session enablement and clear stop controls. Any UI action requires authentication and authorization and may expose only preapproved functions.
5. AI remains a candidate/annotation inside the specifically approved policy; it is never the risk/execution controller.
6. Block new risk-increasing activity on breached limits, journal failures, data loss, adapter uncertainty, broker failures, or material mismatch.
7. Reconcile broker-side orders/fills/positions against internal state at the frequency and depth supported by the verified broker interface and approved policy.
8. Record every decision, order, fill, cost, exposure, operator action, and reconciliation outcome.
9. Maintain a deployment/config rollback procedure that preserves in-flight orders and journal history.
10. Before the first real order, authorize pilot duration, required coverage/sample, review cadence, operational incident threshold, and stop criteria. The code must not invent these values.

## Required pre-deployment and controlled tests

- Slices 7–16 gates are green, approval current, and deployed code/config hashes match the reviewed artifact.
- Live configuration cannot use paper/mock credentials, and paper config cannot route to a live endpoint.
- Missing/expired approval, config change, stale data, journal failure, or unresolved mismatch blocks order placement.
- Pre-trade limits reject non-allow-listed, over-sized, out-of-session, or prohibited orders.
- Risk-veto/direct-bypass tests pass at the live adapter boundary without submitting real orders.
- Non-production tests cover broker rejection, timeout/unknown result, duplicate event, partial fill, cancel race, outage, and recovery before any live smoke test; each live smoke test requires separate explicit approval.
- Stop/kill drill is recorded; operator can verify resulting broker-side order states.
- Console shows true environment, decision timeline, exact risk config, cost assumptions, and reconciliation state.
- Actual fills/cash/positions are reconciled against broker data; mismatches block/page as approved.
- Pilot metrics use real recorded events; no made-up values or retroactive target changes.

## Acceptance gate

Only the approved bounded pilot is allowed. A report compares operations and outcomes with the predeclared plan and lists incidents/deviations. The result is `CONTINUE WITH SAME LIMITS`, `STOP`, or `REVIEW REQUIRED`; the system cannot raise its own capital or risk limits.

## Explicitly out of scope

- Automatic scaling, broadening the universe, raising limits, or switching strategy/model versions.
- Resuming an uncertain order before reconciliation.
- Treating positive returns over a short period as proof of sustainable profitability.

---

# Slice 18 — Bounded Autonomy & Continuous Assurance

**Entry requirement:** The approved restricted live pilot meets its predefined evidence criteria, all reviews pass, and each expanded capability is separately authorized. Otherwise remain at the last safe mode.  
**Main achievement:** NetOS may automate approved routine actions within a narrow versioned envelope while retaining clear supervision, stop conditions, and rollback.

## Features and scope

1. Reuse the repository's `AutonomyLevel` model if present; do not introduce contradictory states. Define permissions, limits, required approvals, and revocation criteria for each level.
2. Separate autonomy for research, paper operation, order proposals, live execution, strategy/model changes, risk configuration, and capital allocation. Authorization for one never grants the others.
3. Keep strategy/model candidates isolated. Promotion requires offline evaluation, frozen artifacts, review, and staged rollout. An AI component cannot approve itself.
4. Support shadow/canary comparison where useful; only the specifically authorized active version may act.
5. Monitor data/signal coverage, distribution drift, fills/slippage, costs, turnover, drawdown, error rates, model latency/failure, and reconciliation health.
6. Use predeclared and explicitly approved thresholds for alerts, stop, and rollback. Code authors do not invent live risk thresholds.
7. Version and audit code, data, strategy, model/provider, prompts/templates where applicable, universe, risk, costs, and autonomy policy.
8. Provide controlled promotion/rollback with approval record, artifact hashes, start time, canary findings, rollback trigger, and active version after rollback.
9. Provide incident paths for stale data, degradation, provider outage, unexpected turnover/cost, risk latch, broker outage, mismatch, and suspected leakage.
10. Recheck regulatory/contractual, broker, data-rights, cost, risk, and operational assumptions on a defined cadence and after material change.
11. Allow AI to be disabled and the deterministic baseline to resume without corrupting order or portfolio state.
12. UI shows active autonomy level, permissions, approved/pending versions, approvals, promotions, health, drift, stop status, and the recorded reason actions/promotions are blocked.
13. Prohibit automatic expansion of capital, limits, universe, or AI permissions without authorized approval.

## Required sandbox and controlled-operation tests

- Table-test positive and negative permissions for every autonomy level; forbidden actions fail closed.
- Missing/expired approval blocks candidate activation; strategy/model cannot self-approve.
- Shadow/canary and active versions are distinguished, and only an authorized version can act.
- Seeded drift/limit inputs trigger expected alerts/actions; normal inputs behave as specified, including any documented hysteresis.
- Rollback restores a previously approved version while preserving all orders, fills, ledger state, and journal history.
- Disabling AI leaves deterministic risk/sizing/execution functional without silently changing the approved risk config.
- Stop and reconciliation blocks work at every autonomy level.
- Any unapproved change in capital, risk, universe, broker, data provider, model/provider, code hash, or policy blocks promotion.
- Review expiry behaves as defined and prevents unauthorized continuation where required.
- Long-run paper/shadow tests record duration and event volume, validate resource bounds, journal continuity, recovery, and monitoring.
- UI/export states the actual active version, limits, approvals, and unresolved incidents.

## Acceptance gate

Only individually approved autonomy permissions operate within versioned limits. Promotion, drift responses, stop, and rollback are inspectable and reproducible. **The target is bounded autonomy, not self-authorizing or unlimited autonomy.**

---

## 2. Cross-slice regression matrix

All slices must extend targeted tests and preserve the following regression obligations unless an explicit, approved requirements change retires one.

| Area | Invariant | Minimum evidence |
|---|---|---|
| Domain models | Invalid objects/states are rejected; immutable values remain immutable | Constructor/invariant/state transition tests |
| Historical data | Timestamps, duplicates/revisions, adjustment hooks, and snapshot hashes remain correct | Unit + fixture integration; real archive coverage labelled separately |
| Strategy baseline | Tier-1 and Tier-2 definitions remain deterministic and versioned | Formula, monthly-selection, tie-break, HOLD/remove-universe tests |
| Cost model | V1/V2 are reproducible and old results are not silently rewritten | Decimal hand-calculation and cost-version regression tests |
| Replay | Same frozen inputs/config reproduce outcomes | Deterministic replay and artifact linkage tests |
| Contamination | Future or unavailable data never affects earlier decisions | Poison-data, timestamp, availability-time and split tests |
| Risk engine | RR-1..RR-9 run as specified and fail closed | Per-rule positive/negative and config/version tests |
| Sizing | Only sizing boundary creates final `OrderRequest` quantity | Direct-bypass tests and invalid quantity/request tests |
| Orders/broker | Idempotency, partial/late events, uncertain outcomes, and restart are safe | Fault injection and reconciliation tests |
| Accounting | Fills, costs, cash, positions, and P&L reconcile | Decimal fixture and end-to-end ledger comparisons |
| Architecture | No forbidden dependency direction or hidden bypass | Existing import-graph checker; zero violations |
| Journal | Decisions link to exact versions and data artifacts | Completeness, deduplication, hash, replay tests |
| UI | Read-only, truthful, provenance-rich; displayed aggregates match records | Browser/UI tests, API contracts, auth/no-mutation tests |
| Security | Secrets stay out of code/logs/artifacts; environments stay isolated | Redaction, secret scan, endpoint-configuration tests |
| Documentation | Statements match demonstrated evidence | Implementation log/status, commands/counts/limitations review |

### Mandatory reporting format for every slice

- Starting commit/hash and `git status`.
- Exact baseline test commands and counts.
- Exact final commands and counts, including skips/xfails/errors.
- Separate counts for unittest, pytest-only fixtures, browser tests, lint, type checks, and import graph as applicable.
- Evidence class: unit, synthetic integration, historical replay, paper, broker sandbox, or live.
- Failure-injection scenarios executed and not executed.
- Fixture/data source and whether data are synthetic.
- Architecture/import-check result.
- Files and docs modified; new ADRs.
- Notion status: updated and re-fetched/verified, or not verified/failed.
- Package/archive path and content hash if created.
- Final status `COMPLETE`, `PARTIALLY COMPLETE`, or `BLOCKED`, unresolved issues, and explicit stop point.

Never invent a test count, command, package path, source, or persisted Notion update. If tooling such as pytest/ruff/mypy/browser tests is missing, state that accurately and do not claim those checks passed.

---

## 3. Universal safety and evidence constraints

- No live endpoints/production credentials before explicit Slice 16/17 approval.
- No order is submitted without deterministic risk approval and sizing; AI output is not approval.
- Unknown order state, required-data staleness, journal persistence failure, missing fills, or material mismatch blocks new risk-increasing actions.
- Risk configs, costs, universe, data, model/provider, strategy, and policy versions are fixed for each decision/evaluation.
- Unknown data remains unknown. Never turn missing records into zero or a generated explanation.
- Synthetic tests prove software behavior, not market alpha, regulatory feasibility, broker compatibility, or live execution quality.
- Live-data shadow predictions must be frozen before outcomes, scored by a read-only evaluator against independently captured market observations, and reported with full trial/coverage/holdout history; simulated fills are not market-outcome truth.
- Material changes in trading behavior require focused tests and updated requirements/ADR.
- Market-data, broker, cost, and current regulatory assumptions must be re-verified against appropriate primary sources near the relevant readiness decision.
- Performance thresholds must be predeclared for a specific evaluation and justified; this roadmap intentionally does not invent minimum Sharpe, return, drawdown, number of trades, test duration, or live capital values.

---

## 4. Open decisions — do not guess these

1. The authoritative post-Slice-7 numbering/scope after reconciliation with the current Stage 3 design and ADRs.
2. Final market-data provider approval and data rights for the separate US and Indian lanes, including corporate-action/symbol-change sources and independent outcome cross-checks. Upstox is the provisional Indian candidate based on successful REST and after-hours WebSocket packet tests; active-session quality and permitted-use confirmation remain pending. Groww market-data requests returned 403 after token generation; ICICI Breeze remains pending account verification and testing.
3. External paper-platform provider/account/API eligibility for each market (US candidate: Alpaca Paper subject to verification). An Indian external paper platform is not required for the initial India pilot, which uses the NetOS internal paper broker; any later external comparator requires separate approval, instrument coverage, data entitlement, paper endpoint, fill-semantics and permitted-use checks.
4. Unverified Indian brokerage components, BSE exchange charges where relevant, and exact GST charge base; separately establish appropriate US costs and fees before US net-performance claims.
5. Production policy for exiting removed instruments (`allow_exit_of_removed_instruments`).
6. Approved live limits: capital, exposure, concentration, drawdown response, order types, products, instruments, and market sessions.
7. First AI use case, source/provider rights, model/provider, confidence semantics, latency and cost budgets.
8. Pre-registered evaluation thresholds, paper-session duration/coverage, and live-pilot stop criteria, separately per market.
9. Exact broker/API/account eligibility, availability of a true non-production sandbox, current contracts, and verified regulatory/contractual route.
10. UI framework, deployment target, authentication and retention policy, and page-specific authorization requirements. Prefer existing repository decisions; create an ADR before diverging.
11. Notion changes/completion claims. A write counts as verified only after fetching the updated content and confirming it persisted.

---

## 5. Authorization procedure for the next slice

Before each slice, the implementer must:

1. Inspect the real checkout, Stage 2/Stage 3 design, ADRs, status, implementation log, and existing tests.
2. Reconcile this roadmap with those artifacts. If requirements conflict, stop and record the proposed resolution before coding.
3. Run the actual baseline tests and import checker and save the output.
4. Implement only the named slice and approved prerequisites.
5. Add the slice's specific tests and run the full configured suite plus relevant failure injections.
6. Update implementation log, status, design docs, and ADRs; verify Notion writes by re-fetching them.
7. Package the tested repository or record its commit/hash and explain any sandbox-reset reconstruction.
8. Produce the mandatory test report, state the completion level, list limitations, and stop. Do not begin the following slice.

**3 December 2026 update:** ADR-53 adds an opt-in runtime deny-only monitor after ADR-52
process fault qualification. See `../paper-deny-supervisor.md`. Deployment trust/isolation,
independent retention, capacity/STOP-latency soak and actual feed qualification remain open.
The first paper lane remains blocked pending those operating gates.

**3 December 2026 capacity update:** ADR-54 completes a bounded synthetic capacity/STOP
experiment and its measured checkpoint/cancellation fixes. Same-bounds normal STOP confirms
within 1.045 seconds; monitor/risk saturation refuses safely without resetting histories.
See `../paper-capacity-qualification.md` and dated progress for evidence and limits. This does
not qualify a full-day envelope or actual feed. Next is an operator-bound first-session
preflight and active-session provider permission/quality; trusted provisioning, independent
retention and coherent rollback remain open. Phase 3 is PARTIALLY COMPLETE.

**4 December 2026 operator-preflight update:** ADR-55 implements read-only first-start
inspection and opt-in signed duration/action/cancellation/storage/monitor bounds. The bounded
synthetic first-start/STOP/close/fresh-process read-only rehearsal passes. See
`../paper-operator-preflight.md`. The owner confirms Upstox permission and active-market
capture are both pending. Complete actual operator inputs/host provisioning and retention,
then repeat the bounded preflight; resolve permission/capture before connecting data.
Phase 3 remains PARTIALLY COMPLETE; no operating lane or paid release is qualified.

**Immediate next action:** continue audit remediation against the current checkout, following `docs/remediation-progress.md` and the reconciliation plan. Close evidence-integrity and execution defects before dashboard/US expansion or an unattended paper session. In parallel, resolve provider rights, source history/corporate actions and complete active-session qualification. Preserve the distinction between committed infrastructure and operational evidence; the existing after-hours capture does not satisfy an active-session gate.
