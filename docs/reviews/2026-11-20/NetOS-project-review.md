# NetOS project review and readiness assessment

Review date: 20 November 2026. Checkout: `ee7a796354491f69fd097343c3d0002e375e1a50`, including the pre-existing uncommitted Slice 13C work. Intended product confirmed by the owner: **paid buy/sell signals**. Current testing objective: private paper trading.

NetOS has a substantial research and engineering foundation. It has not reached a defensible paper-performance or paid-signal release gate. The most consequential gaps are enforcement between components, reliable market evidence, and the transition from personal research to a paid research service. More agents or more APIs will not resolve those gaps.

The next useful milestone is one governed Indian-equity paper experiment, with trustworthy data timing, recoverable state, immutable forecasts, and a deliberately specified signal policy. A paid release follows a separate product and compliance gate.

## 1. What NetOS currently is

The implemented trading decisions come from equal-weight buy-and-hold and 12–1 month momentum. The AI disclosure overlay can change candidate confidence and attribution; confidence does not enter risk or sizing, so the overlay cannot change trading economics through that mechanism. The independent prediction ledger provides a useful foundation for evaluating a future signal product, but it is not a complete signal-generation and subscription-delivery service.

The project has five conceptual planes: operator governance, data, intelligence, deterministic risk/execution, and observability. Research is isolated by dependency rules. Offline composition lives in `simulation/`; network-capable provider integrations live in separate leaf packages. This is a sensible structure worth preserving.

The current checkout contains more than the README describes: Slice 13A provider qualification, 13B feed infrastructure, and uncommitted 13C internal paper-broker work. The canonical roadmap matches the copy in the Obsidian vault byte for byte. Nevertheless, there is no demonstrated operational market lane, no complete governed quote-driven paper runner, and no evidence here of a profitable signal policy.

The vault records a useful evolution: social-media demonstrations and broad agent research led to evidence grading, deterministic baselines, bounded AI assistance and staged implementation. Preserve that evidence discipline. The original ambition to earn money is still a hypothesis the experiment must test. The paid-signal direction now requires a new requirements baseline alongside the personal paper-trading baseline.

Project context comes from the [conversation export](</Users/yoboxo/Developer/Developer/Claude Data/NetOS/Reverse Engineer Trading Agent.md>), [research notes](</Users/yoboxo/Developer/Developer/Claude Data/NetOS/ai_trading_agents_research_notes.md>), [initial understanding report](</Users/yoboxo/Developer/Developer/Claude Data/NetOS/00-Project-Understanding-Report.md>) and [canonical roadmap](/Users/yoboxo/Developer/NetOS/docs/roadmap/NetOS_Post_Slice_7_Roadmap.md). Current code, tests and later decisions take precedence over historical completion claims.

| Capability | Evidence in this checkout | Assessment |
|---|---|---|
| Domain contracts and deterministic baselines | Constructors, strategy definitions, tests | Substantial implementation |
| Risk and sizing | RR checks, quantity ceilings, separate sizing | Useful core; pending-order accounting needs correction |
| Orders and recovery | Lifecycle manager, quarantine, checkpoints, settlement tests | Substantial components; fresh-process paper recovery remains open |
| Decision observability | Durable hash-chained journal and read-only console | Useful local research tooling |
| Historical research | Replay, split guards, protocol/trial machinery, extended metrics | Strong intent; execution-harness availability defect invalidates reliance on that path |
| AI trading contribution | Bounded confidence-only overlay | No current mechanism for incremental portfolio return |
| Live data | Upstox mapper/transport/capture and provisional qualification | Active-session and use-rights gates unresolved in supplied evidence |
| Internal paper execution | Tick/depth fills, explicit assumptions, independent ledger calculation | Engineering prototype; reproduced integrity defects |
| Governance | Domain representations and injected configuration | Operator control plane not implemented |
| Paid signals | Prediction records and evaluator | Product, research-service compliance, distribution, and customer security are missing |

## 2. Verification and scope

The review inventories 405 source/configuration/documentation files, approximately 54,215 lines, excluding generated artifacts. `source-manifest.json` records hashes. Manual analysis concentrated on decision, execution, data-quality, evidence, governance, packaging, and paid-service boundaries. The long vault conversation was indexed and relevant turns reviewed alongside the research notes, understanding report, and roadmap. This is a broad, evidence-based project audit, **not a claim that every line or every historical assertion was individually certified**. Original research PDFs/videos, duplicate ZIP deliveries, unrelated investment material, and account-recovery documents were not read. Their absence from the review does not conceal a claimed verification.

| Check | Actual result |
|---|---|
| `.venv/bin/python -m pytest -q` | **1,305 passed; 115 subtests passed**, 97.40 seconds |
| Three configured frontend Node suites | **43 passed**, no failures/skips |
| `scripts/check_import_graph.py` | **0 violations** |
| `mypy domain shared` | **Passed**, 42 source files; narrow scope only |
| `ruff check .` on the starting tree | **1,760 findings**, including 1,626 E501 line-length findings |
| `ruff format --check .` on the starting tree | **84 files would be reformatted**, 306 already formatted |
| Provider-probe tests with their required import path | **30 passed; 1 skipped**, operator reports absent |
| Wheel build with isolated build dependencies | **Built successfully**, but runtime packages and assets omitted |
| New audit diagnostics | **12 defects/gaps reproduced** using synthetic inputs, no provider calls |
| New review skill | Validated with the bundled skill validator |

Execution environment was Python 3.14.6, Node 20.20.2 and Ruff 0.16.9. The CI workflow selects Python 3.12; that separate environment was not reproduced. Probe tests are outside the main configured `tests/` suite. Running them directly from the root without their import path initially produced four collection errors; adding `PYTHONPATH=indian_market_api_probe` resolved collection. The initial no-isolation wheel attempt failed because the local environment lacks setuptools; the subsequent isolated build succeeded. No live broker, market-data, or model API was invoked.

Passing existing tests is valuable, but it does not establish the missing invariants below. The audit script deliberately reports observed defects; its output is not an acceptance-test pass. Application code and the owner's existing edits were preserved.

## 3. Findings requiring correction

Priority is tied to the next use: **P1** blocks trustworthy paper evidence or paid-signal launch; **P2** is important before the named extension or deployment. No finding here alleges an actual loss or compromised production system.

### F01 Operator governance is absent from the runtime

**P1 — documented omission, confirmed in code.** The four `governance` package files are empty. Risk receives an injected kill-switch enum; the offline pipeline uses a fixed config and records autonomy zero. This is not a durable operator-controlled stop, permission state, strategy promotion registry, or independent revocation path. The governance addendum explicitly requires these before paper sessions.

Implement one operator-owned paper-session authorization record: active strategy/config hashes, market, permitted instruments, approved limits, expiry, mode, and revocation state. Check authority before each new order and on restart. Specify separately what a stop does to resting orders, pending signal publication, and already published signals. Disabling new risk must not silently cancel the ability to reconcile or manage existing exposure.

**Acceptance:** activate stop while work is queued and while a partial fill exists; prove no subsequent forbidden order or new signal publication occurs. Restart into stopped mode. Missing, stale or mismatched authorization fails closed. Research and model processes cannot approve their own changes. Preserve an explicit operator recovery procedure.

### F02 Repeated ticks replenish executable liquidity

**P1 — reproduced.** [Paper tick handling](/Users/yoboxo/Developer/NetOS/risk_execution/broker/adapters/paper_internal.py:178) recreates liquidity on every `on_tick` call. A 20-share order given exactly the same 10-share quote packet twice receives two 10-share fills. Sharing depth within one call does not prevent reuse across calls.

Introduce durable packet identity and content-conflict handling. A duplicate receive must not create liquidity. For distinct snapshots with unchanged displayed depth, define conservative replenishment assumptions; a different packet is not proof that the book has replenished after your hypothetical trade.

**Acceptance:** replay an identical frame before and after restart, including after a partial fill. Cash, fills and remaining liquidity remain unchanged. Conflicting payload reuse is quarantined. Report the residual limits of snapshot-based execution.

### F03 Quote validity and session information do not survive the execution boundary

**P1 — reproduced boundary gap.** [Quote conversion](/Users/yoboxo/Developer/NetOS/simulation/multi_market/paper_feed.py:24) checks the lane and copies fields, but does not enforce quote validity, age or session policy. `MarketTick` has no session or quote-quality verdict. A tick with an event time one day old and a current receive time can fill a new order.

Fresh receipt alone cannot prove executable prices. Introduce a validated execution observation carrying admissibility, source identity and relevant timestamps. Reject unsupported sessions and malformed/crossed/non-finite books under an explicit policy. Validate both conversion and broker-facing contracts.

**Important nuance:** Upstox `ltt` is last-trade time, not necessarily order-book update time. An old last trade can coexist with a fresh book. Establish separate freshness semantics rather than applying one arbitrary timeout to every field. Official documentation distinguishes LTPC, book levels, current tick time and market status. [Upstox V3 feed documentation](https://upstox.com/developer/api-documentation/v3/get-market-data-feed/)

**Acceptance:** fresh transport plus stale book, fresh book plus old last trade, closed/pre-open/unknown session, crossed levels, future timestamps, and invalid prices produce the declared outcomes. No silent fallback from unknown freshness to usable data.

### F04 Order expiry depends on another tick for that same instrument

**P2 before unattended sessions — reproduced.** TTL is checked only among orders matching the incoming tick's instrument. With TTL 10 seconds, an order remains acknowledged after the broker advances 100 seconds on another instrument. An illiquid or disconnected instrument can leave orders resting indefinitely.

Add an injected scheduler/heartbeat expiry operation independent of instrument updates. Record terminal expiry/cancellation events and notify lifecycle state even without a fill.

**Acceptance:** no further quotes, another-symbol-only quotes, shutdown and restart all enforce the same TTL. Preserve fills already booked; expire only the remainder.

### F05 A higher revision bypasses delivery-lag rejection

**P1 — reproduced.** In [observation quality](/Users/yoboxo/Developer/NetOS/data/live/quality.py:79), the revision branch precedes the lag check. A record arriving 600 seconds late is rejected as `LATE`; revision 1 arriving 601 seconds late becomes usable `CORRECTION_ACCEPTED` under a 60-second lag policy. It also refreshes the instrument's usable-seen state.

Apply timing/validity rules to every revision. Distinguish historical corrections useful for later analysis from current decision inputs. Retain corrections without rewriting what was visible to earlier decisions.

**Acceptance:** revisions of late, rejected and previously accepted observations cannot evade the active policy or make stale market data appear current.

### F06 Invalid bytes can mark the feed usable

**P1 at the session gate — reproduced.** [Feed processing](/Users/yoboxo/Developer/NetOS/data/live/feed_pipeline.py:24) updates supervision before mapping. A malformed frame produces `DECODE_ERROR`, yet `pipe.usable(now)` returns true. The current supervisor measures transport-frame activity, not valid instrument coverage.

Keep transport liveness as a distinct metric. Session readiness must additionally require successful mapping, admissible observations for required instruments, freshness and allowed market phase. A market-status-only packet should not establish price coverage.

**Acceptance:** repeated malformed bytes or one active symbol cannot mask missing required instruments. Monitor the gate on a timer during silence, not only when another frame arrives.

### F07 Redeclaring a holdout erases its exposure history

**P1 before confirmatory claims — reproduced.** [The newer holdout registry](/Users/yoboxo/Developer/NetOS/research/confirmatory/protocol.py:144) assigns `exposed=False` on every `declare`. Declare → expose → declare the same ID makes overlap protection disappear.

Make declaration write-once/idempotent for identical immutable boundaries and reject conflicts. Exposure must be monotonic and retained across restart. Reconcile this newer registry with the existing `research/trials/holdout.py` contract; avoid two implementations drifting on the same scientific guarantee.

**Acceptance:** same-ID redeclaration, changed-ID overlapping windows, changed boundaries, restart and repeated calls never make inspected data untouched again. Use one declared interval-boundary convention.

### F08 Pending sells release risk headroom before they fill

**P1 — reproduced.** [Exposure projection](/Users/yoboxo/Developer/NetOS/risk_execution/risk_engine/engine.py:380) subtracts pending sells. With equity 1,000,000, holdings 800,000 and an 800,000 gross limit, a pending 200,000 sale allows a separate 200,000 buy. If the buy fills first, holdings can exceed the approved limit. The sizer also credits pending sell proceeds for its instrument.

Use worst-case outstanding exposure: held positions plus risk-increasing orders. Reserve cash and fees across all pending buys. Release cash and risk only after confirmed fills, or implement an explicit dependency that prevents the buy until its funding sell fills. A sells-first sort in an offline simulator does not guarantee event ordering in a quote-driven system.

**Acceptance:** reordered fills, failed sell, partial sell, delayed cancellation and different-symbol ticks preserve exposure/cash bounds at every intermediate state. Revalidate an expired or materially changed approval before submission.

### F09 Conflicting idempotency payloads are accepted as ordinary retries

**P2 — reproduced.** The simulated broker returns the old order when a key is reused with a different quantity: request 10 shares, then 20 under the same key; response is simply duplicate quantity 10. Lifecycle protections elsewhere do not make this broker contract unambiguous.

Associate keys with a fingerprint of account, instrument, side, quantity, order type and price terms. Identical retries are safe; different payloads under one key fail closed and surface an incident.

**Acceptance:** change each economically relevant field independently, including after restore. Never silently return success for a different request.

### F10 Forecast corrections accept impossible chronology

**P1 for a signal track record — reproduced.** [Prediction correction](/Users/yoboxo/Developer/NetOS/observability/prediction_ledger/ledger.py:68) checks the old forecast's start boundary, but omits the original recording-time/creation-time checks. A correction supposedly committed at T+1 second can contain a creation/input time two hours later, beyond its outcome window, and remain scoreable.

Enforce immutable forecast identity and original freeze boundaries, new-record chronology and monotonic commit order. Prevent corrections from changing horizons or targets to evade a freeze. A caller-supplied historical timestamp is not independent proof of publication time.

For paid signals, also retain the original-issued forecast and score its outcome even when a later invalidation is recorded. Otherwise post-outcome exclusions can make the headline sample look better. Publish exclusions and amendments as a separate sensitivity view with full denominators.

**Acceptance:** future-created and backdated corrections fail; changing target/window cannot resurrect a late record. Scoring is reproducible from the original issued record plus append-only amendments and a separately retained publication receipt.

### F11 The wheel omits implemented packages and dashboard assets

**P2 before deployment — built artifact inspected.** The explicit setuptools list predates much of the implementation. The built wheel omits `data.live`, `markets`, `prediction_ledger`, `model_providers`, `console_api`, research subpackages, multi-market sessions and the external-paper package. Frontend static assets are absent too. See `packaging-results.json` for inspected examples and wheel hash.

Use complete package discovery or a maintained explicit list, include static assets through package resources, and define supported entry points. Declare/lock compatible dependencies, including the tested WebSocket API range. Package success and checkout imports are different checks.

**Acceptance:** install the wheel into an empty environment outside the repository, import every supported runtime path, start the read-only console with packaged assets, and run a small offline replay. No editable-install or current-directory assistance.

### F12 The execution harness ignores the supplied availability ledger

**P1 — highest-confidence research-integrity defect, reproduced.** `PipelineHarness` inherits a constructor accepting an availability ledger, but its separate [execution path](/Users/yoboxo/Developer/NetOS/simulation/runner.py:273) always constructs `HistoricalReplay`. Its override also omits the parent's availability-ledger contribution to data identity.

The diagnostic supplies a ledger where every observation becomes available 2,000 days after test start. No record is available during the evaluation window. The harness nevertheless reports `COMPLETED` and submits **six orders**. Source-time guards in `ResearchHarness` therefore do not protect this subclass.

Share a tested replay/identity selection contract, or explicitly reject availability-ledger arguments until supported. Ensure bars used for fills, marks, features, cycle generation and data-version identity use the intended availability rules.

**Acceptance:** poison availability timestamps and late revisions; no unavailable input affects an order or mark. Changing availability changes the recorded identity where relevant. Verify through the exact public execution entry point, not only a helper or the parent harness.

### F13 Intraday brokerage caps reset on every partial fill

**P2 before intraday evaluation — reproduced.** The calculator describes brokerage as per order, but tick execution calculates each partial fill independently. One 10,000-share intraday order at 100, filled in two halves, books 40 of brokerage instead of the schedule's 20 cap. The independent ledger agrees because it reuses the same fee outputs; reconciliation does not validate the fee contract.

Track cumulative order-level fees and incremental accruals, with broker-specific rounding and daily/per-security components where applicable. Preserve historical schedule outputs; introduce a versioned booking policy rather than silently rewriting old evaluations.

**Acceptance:** one fill and many partial fills produce the same capped order-level brokerage. Distinguish per-order, per-fill, per-day and delivery-debit charges.

## 4. Missing capabilities that matter as much as bugs

### F14 There is no economic link from the AI overlay to trading outcomes

**P1 for an AI-driven signal claim — documented and verified in the call paths.** The current overlay changes confidence while preserving the baseline action and size hint. Neither risk nor sizing uses confidence. Slice 12's identical portfolio paths are an expected design consequence, not a useful test of AI trading skill.

First choose a falsifiable AI use case. A sensible candidate is extracting a specific, timestamped disclosure fact and testing whether its forecast adds information at a declared horizon. Compare against momentum, equal weight, a market benchmark, and a simple non-LLM extraction rule. Evaluate factual extraction, forecast quality and trade economics separately.

Only after useful information is demonstrated should an approved contract permit a limited economic influence, such as a bounded entry veto or ranking adjustment. Do not directly map the LLM's self-reported confidence to capital. Calibrate it against outcomes and keep deterministic limits authoritative. Account for model cost and latency even when portfolio paths are identical.

### F15 The configured quality gate is not green

**P2 — verified.** CI runs Ruff lint and format checks before tests, so the current tree would fail those configured checks even though tests pass. Most lint findings are line-length/style issues; they should not be presented as 1,760 trading defects. There are also undefined-name warnings in the provider probe's defensive/dead branch and other maintainability warnings.

Clean or explicitly scope the baseline in a dedicated mechanical change, then enforce no regression. Keep type-check scope honest: `domain shared` is not a type check of the execution or feed stack. Add frontend suites and package installation to CI. The provider-probe suite currently has a separate invocation and a skipped evidence check.

### F16 Component integration does not yet establish an operational paper service

**P1 before unattended paper sessions — inspected omission.** `PipelineHarness` constructs the bar-based simulator directly. The internal paper broker has no durable restore contract for its orders, fill records and consumed tick identities. The Slice 13C feed-to-fill test constructs an `OrderRequest` directly; it does not demonstrate the entire governed strategy → risk → sizing → tick execution → settlement → journal chain. Earlier restart tests retain or fake broker state in scenarios that do not demonstrate a completely rebuilt internal paper broker.

Build one explicit paper composition boundary and lifecycle. It must warm history, ingest/capture, validate observations, build features, run strategy, check authority/risk, reserve cash, size, execute ticks, settle, reconcile and publish artifacts. Restore every stateful component from an authoritative checkpoint or verified replay. Define crash boundaries rather than claiming that several independent snapshots form a transaction.

Bound `FeedPipeline.results`, supervisor event history and other growing in-memory collections. Current capture/readers materialize entire files and readers can re-verify history repeatedly. That is acceptable for small offline experiments; measure full-session memory, startup time, write latency and disk usage before long sessions. Prefer streaming summaries, partitioned artifacts and a single-writer lock initially. Add a database only when transaction/concurrency needs justify it.

**Acceptance:** fresh-process recovery after order acceptance, partial fill, fee booking and settlement; disk full; journal failure; provider silence; corrupted/truncated checkpoint; concurrent startup. Zero duplicate financial effects and no unapproved continuation.

## 5. Market evidence still missing

The Upstox qualification record dated 12 November shows successful REST and after-hours WebSocket payload delivery. It explicitly leaves active-session quality and use rights pending. Nothing reviewed supplies a later qualification. Token access is useful technical evidence; it does not prove licensed commercial redistribution or derived-data use.

Before interpreting Indian paper performance, establish:

- A versioned instrument master covering venue, canonical identity, symbol/ISIN changes, tick sizes, lot/freeze rules, tradability and effective dates. An INR currency check does not establish NSE identity.
- Enough licensed history to warm the 12–1 month strategy, with point-in-time universes including removals/delistings. A successful five-minute feed capture does not supply twelve months of feature history.
- A corporate-action source and separate research-adjusted prices from as-traded execution prices. Split/bonus adjustment math exists; the actual event source, dividend cash flows and held-position transformations remain open. Detect unsupported events and suspend affected evidence instead of reporting misleading returns.
- Finalized bar semantics. A current daily candle must not be presented as a completed daily observation; later revisions cannot rewrite an earlier decision.
- A market calendar covering holidays, special sessions, halts, auctions and timezone rules. Lane metadata naming a calendar is not an implemented calendar service.
- Comparable benchmark returns: total-return versus price-return policy, cash treatment, risk-free opportunity cost, costs and holding periods. Profits during a rising market do not establish skill.

The paper fill assumptions are explicitly uncalibrated: 1-second latency, 2-bps extra slippage, 50% displayed-depth participation and 300-second TTL. Fifty percent participation is a material capacity assumption; it is not inherently conservative. Test several predeclared adverse execution scenarios, retain failures, and label results conditional on those assumptions. Paper platforms also omit real-world effects; Alpaca documents omitted dividends and fills not constrained by displayed NBBO quantities. It can be a comparator, not ground truth. [Alpaca paper-trading documentation](https://docs.alpaca.markets/us/v1.4.2/docs/paper-trading)

Complete costs for the actual venue, broker and trading style: brokerage, statutory/exchange fees, delivery debit charges where relevant, spread, slippage, impact and failed execution. Keep income-tax treatment distinct from transaction taxes; it depends on the operator/customer situation. Also report data, model and infrastructure expense separately from portfolio transaction-cost P&L. The historical `verified` flag means only part of the schedule was verified; it is not a blanket approval of the full cost model.

## 6. The paid buy and sell signal product

This is a change in requirements. Stage 1 and RR-6 explicitly restrict the current system to personal/family operation pending separate regulatory review. Keep that restriction for the personal paper executor, and write a new product baseline for paid signals. Selling signals need not entail operating customer brokerage accounts; do not add that responsibility to the first release.

### Regulatory and data-rights gate

Obtain an India-specific classification and compliance plan for the exact paid service before launch. SEBI's February 2026 Research Analysts master circular addresses research services for consideration, AI-related responsibility/disclosure, research-report records and restrictions on guaranteed-return representations. These provisions are directly relevant to a paid buy/sell product; the precise registration and operating obligations need to be settled against the actual service. An educational or no-advice label does not itself resolve that classification. [SEBI Research Analysts master circular](https://www.sebi.gov.in/sebi_data/attachdocs/feb-2026/1770375507051.pdf)

For an RA service, onboarding also requires consent to prescribed service terms before charging or delivering research. Translate the applicable terms, disclosures, fee/refund rules and grievance process into the product contract. [SEBI master circular, section 1.12](https://www.sebi.gov.in/sebi_data/attachdocs/feb-2026/1770375507051.pdf)

Do not treat the February document as the end of the rules review. The October 23 circular, effective November 8, updates client interaction records: it retains fee-paying-client KYC and records from the first interaction, generally for five years, with a specific institutional-call-recording relaxation. An ordinary subscription database is insufficient for these obligations. [SEBI October 2026 records circular](https://www.sebi.gov.in/sebi_data/attachdocs/oct-2026/1792753022042.pdf)

Performance marketing needs its own approval. SEBI operationalized PaRRVA for verified risk/return metrics in 2026. Resolve current eligibility, enrollment and permitted communications before showing performance to prospective subscribers. In particular, establish whether the proposed paper/model results can support the contemplated claim; an internally reproducible backtest or timestamped paper ledger is not automatically a PaRRVA-verified track record. This assessment does not certify that eligibility. [SEBI PaRRVA operationalization circular](https://www.sebi.gov.in/sebi_data/attachdocs/apr-2026/1777473564120.pdf)

If automated customer execution is added later, it creates a separate broker/algo-provider assessment. NSE's FAQ describes black-box provider RA registration and trading-member hosting, distinguishes the self-hosted tech-savvy route, and says API orders require tagging even below the 10-OPS threshold. Staying below 10 OPS is therefore not a general exemption. Do not apply those execution requirements indiscriminately to today's signal-only product. [NSE retail-algo FAQ](https://nsearchives.nseindia.com/web/sites/default/files/inline-files/FAQ_Retail%20Algo_03112025_NSE.pdf)

Separately confirm commercial market-data display, non-display calculations, storage, derived signals and subscriber delivery. NSE's non-display policy includes automated calculations and internally derived values; its data policy covers sharing/distribution. Obtain the appropriate provider/exchange agreement for the actual use. [NSE non-display policy](https://nsearchives.nseindia.com/web/sites/default/files/inline-files/Non_Display_Policy.pdf), [NSE data policy](https://www.nseindia.com/static/market-data/nse-data-policy)

Upstox documents its Analytics Token as free and read-only, without order-placement capability. That supports an isolated personal-data collector; it does not establish resale or paid-signal licensing. [Upstox Analytics Token documentation](https://upstox.com/developer/api-documentation/analytics-token/)

### A signal must have a precise lifecycle

Freeze a signal ID, issue/commit/publication times, instrument and venue, horizon, action, entry/reference-price rule, expiry and exit/invalidation policy, research references, model/prompt/config version and evidence class. If stop/target levels are supplied, define gap and trigger semantics before evaluation. Distinguish a forecast invalidation from deleting a losing historical result.

Store delivery receipts separately: queued, published, delivered, failed, retried and expired. Retrying a notification must not issue a second trade idea. Evaluate returns from the first realistically accessible price after publication and declared delay, not a price only the server saw before subscribers could act. Show amendments without replacing the original signal.

Define how signals form a portfolio: simultaneous buys, available cash, conflicting signals, existing positions and the meaning of SELL for a subscriber who does not own the stock. A collection of individually attractive ideas is not automatically a feasible portfolio. Present standardized model-portfolio results with their assumptions; they are not customer realized returns.

### Minimum paid-service infrastructure

Use a production service boundary separate from the local read-only console. Add authenticated users, account recovery, explicit subscriber entitlements, authorized artifact access, billing-webhook signature checks, idempotent subscription state, cancellation/refund handling, notification preferences, privacy/retention controls, abuse limits, incident handling and backups. Verify cross-user access denial. Keep broker credentials out of scope for a signal-only launch.

Instrument service economics: subscription revenue less data licensing, model calls, hosting, delivery, payments and support. Shared analysis can reduce duplicate inference, but subscriber count does not increase liquidity or strategy capacity. Measure publication-to-delivery latency at the first and last subscriber, and performance sensitivity as followers act on the same small universe. Document personal trading/conflict handling with the compliance plan.

Validate willingness to pay for a specific benefit: verifiable research, transparent signals, disciplined tracking and useful workflow. A paid product requires a credible benefit even if AI fails to improve on momentum. Do not design pricing around an assumed trading edge that has not been demonstrated.

## 7. Evaluation design improvements

Separate four questions: does the software behave correctly; are forecasts informative; can a feasible strategy earn benchmark-relative returns after realistic costs; and does the service deliver the promised customer benefit? Each needs its own evidence.

Predeclare the universe, horizon, benchmark, primary metric, economic effect, risk limits, sample/coverage rules, exclusions, execution assumptions and failure criteria. Record every variant tried. Freeze future windows before seeing outcomes. Classify reused data as exploratory. Fix F07/F10/F12 before relying on any confirmatory label.

Preserve the implemented model-cutoff/provenance guards: unknown cutoffs already downgrade AI evaluation, and a test window overlapping the declared cutoff is exploratory. Establish the actual provider/model version and authoritative cutoff for a real study. The instruction to use only supplied documents is not evidence that historical outcomes are absent from model knowledge. A prospective, timestamped study after the relevant cutoff is stronger evidence than a retrospective prompt experiment. Record provider/model changes as study changes, including changes behind a mutable model alias.

Test the AI layer against adversarial source documents, conflicting entities, missing dates and unsupported numerical claims. Require output claims to reference the exact captured source and evaluate factual correctness independently of schema validity. The current restricted schema and lack of tools are useful controls; they do not establish the truth of an otherwise well-formed interpretation. Define abstention and provider-failure behavior before measuring signal coverage.

Count independent information, not packets. Monthly momentum decisions do not become thousands of independent experiments because thousands of ticks or many correlated instruments were recorded. Overlapping forecast horizons and shared market dates require dependence-aware uncertainty estimates. The signal diagnostic currently uses an IID bootstrap, and prediction summaries use a Wilson interval; those calculations do not establish independence. Group/block by an appropriate time unit and document the effective sample and assumptions. Avoid selecting the better market or prompt after viewing results.

Include market exposure/beta, time in market, turnover, drawdown depth and duration, concentration, downside/cost sensitivity, unfilled ideas and opportunity coverage. Distinguish information coefficients and hit rates from executable returns. A high hit rate with adverse payoff asymmetry can lose money. Preserve all failures, missing data, late signals and abstentions in the denominator.

Use local deterministic replay for reproducibility, and separately retain evidence of when forecasts actually existed. Hash chains detect many edits but cannot by themselves prove history against whole-chain replacement or suffix deletion. Retain independent signed/checkpointed heads and publication receipts. File- and import-level restrictions are not operating-system access controls.

## 8. Operational and security improvements

Keep the local console's loopback/read-only boundary. Its host/origin checks, CSP and output escaping are useful. Do not expose the stdlib HTTP server as the paid product by changing its bind address.

Create a small operational dashboard showing required-instrument freshness, feed/mapper health, last decision, pending orders, unsettled fills, reconciliation state, durable-stop state, active versions, publication backlog, delivery failures, disk space and budget consumption. Alerts need an acknowledged response and a tested restart/stop runbook; a log entry alone does not summon an operator.

Define single-writer ownership and prevent concurrent session starts. Exercise backup restoration and recovery objectives. Retention policies must cover raw feeds, model inputs/outputs, forecasts, client data and legal research records, with rights restrictions attached to the source.

Use separate process/OS credentials and restricted network/filesystem access for research, inference, capture and execution/publication when those components can run untrusted work. AST import restrictions and frozen dataclasses improve engineering discipline; they do not stop arbitrary Python or a process with shared permissions from accessing files or secrets.

The vault folder contains files whose names indicate account-recovery material. They were deliberately excluded and not opened. Keep such material outside the project knowledge-ingestion boundary; no assumption is made here that its contents are valid or exposed.

## 9. Recommended sequence with completion gates

### First: close evidence and execution defects

Fix F02, F03, F05, F06, F07, F08, F10 and F12 with ordinary regression tests of the intended safe behavior. Address TTL, conflicting retry payloads and fee scope according to the approved pilot style. Re-run the configured suite and import checks. A defect-detection diagnostic is not the final regression suite.

**Complete when:** unavailable/corrupt/repeated inputs cannot create orders or extra liquidity; intermediate pending-order states obey limits; holdouts and original forecasts cannot be reset; all relevant public entry points enforce those properties.

### Second: establish the smallest governed paper session

Implement the overdue governance prerequisites and the complete tick-driven paper composition/recovery contract. Limit the initial experiment to Indian equities, approved instruments and one declared strategy policy, with Tier-1 as comparator. Keep US expansion and an external paper comparator independent follow-ups. They should not delay learning whether the first Indian session is trustworthy.

**Complete when:** the session starts only with an approved manifest, runs through the whole decision chain, stops independently, restores from a fresh process and reconciles without duplicate effects. Failure scenarios and resource bounds are demonstrated, not inferred from component tests.

### Third: qualify data and collect exploratory evidence

Close provider rights and active-session technical checks for the intended private study. Obtain history/corporate-action/universe inputs. Capture normal sessions, open/close behavior, sparse trading, disconnect/reconnect and outages. Choose thresholds from observations, then freeze them for evaluation.

**Complete when:** source provenance and timing semantics are documented, raw/replay results match, required coverage is measured and all observed gaps remain visible. Duration/event targets and permissible risk limits are owner decisions to predeclare, not numbers invented by this review.

### Fourth: define and test the signal policy

Specify the actual paid buy/sell output and delivery-aware outcome policy. Measure deterministic signals first. Evaluate a narrowly scoped AI signal independently. Keep a future holdout untouched until the policy, thresholds and primary metrics are frozen.

**Complete when:** a reproducible, costed, benchmark-comparable and statistically qualified report supports the stated claim, including negative/ambiguous outcomes. Failure to demonstrate an AI edge is an acceptable finding; changing the tested policy requires a new version and trial record.

### Fifth: release the paid service through its own gate

Complete the regulatory/service classification, commercial data rights, customer terms and performance-presentation policy, authentication/entitlements, billing, delivery, immutable signal history and operations. Test a small controlled release before general availability.

**Complete when:** customers can understand what they bought, access only authorized content, see timely and accurately labelled signals, and inspect a history that retains losing ideas and amendments. Compliance and product-operation evidence are distinct from a profitable paper chart.

## 10. Decisions the owner still needs to make

The product category is now clear: paid buy/sell signals. Remaining decisions are the target customer, permitted universe, delivery versus intraday horizon, precise entry/exit policy, approved risk and concentration limits, success metric against a benchmark, minimum economic benefit, evaluation power/coverage thresholds, and the supported service hours/latency. These choices determine the next implementation. Defaults in tests are not owner approvals.

Preserve the original intent from the vault: profitability is the objective, and losing periods must remain visible. An objective to earn consistently over time cannot be implemented as a guarantee of a profitable trade/day/month. Define success and stopping rules in measurable terms before observing the confirmatory results.

## 11. Improvements to the development process

Use one canonical checkout and reviewable commits as the source of delivered state. The chat history contains repeated sandbox resets and ZIP reconstruction; those explain why successful slice reports sometimes described incomplete cumulative trees. Retain ZIPs as archives, but stop applying them as the routine authoritative merge process. Package and test the exact committed revision, and record uncommitted additions explicitly.

Add a current capability matrix linking each requirement to its implemented enforcement, actual test and evidence class. Preserve historical stage reports while updating README/current-state summaries. A completed design, a completed slice, an operational session and validated economic performance are different milestones.

Consolidate semantics rather than multiplying frameworks: one replay selection contract; harmonized holdout protection; explicit canonical observation/quote conversion; consistent order-fee scope; and one governed session boundary. The present evidence does not justify adding a multi-agent orchestration framework, reinforcement learning, online self-modification, a new market or a distributed event platform as the next task.

## 12. Artifacts delivered by this review

- This assessment, with reproducible findings and completion gates.
- `readiness_probes.py` and `probe-results.json`: twelve offline diagnostic reproductions.
- `packaging-results.json`: actual wheel inspection.
- `source-manifest.json`: starting source snapshot inventory and vault-context fingerprints.
- An installed reusable [NetOS readiness review skill](/Users/yoboxo/.codex/skills/netos-readiness-review/SKILL.md), created using the [skill-creator skill](/Users/yoboxo/.codex/skills/.system/skill-creator/SKILL.md). It preserves NetOS-specific review invariants and points future sessions back to current code and evidence.

No trading behavior, risk limits, provider qualification, historical results or vault notes were changed by this review. The remaining work is concrete: make the paper experiment trustworthy, establish whether its signals add value, then qualify and build the paid signal service.
