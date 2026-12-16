# Audit remediation progress

## Operator setup recheck — 2026-12-14T23:38:27+05:30

The owner requests continuation. Recheck confirms that the `netosoperator` account
and public bootstrap export are still absent; the analytics-token environment is
still absent. Reopen Users & Groups → Add User and observe the native administrator
password sheet again. Account creation cannot proceed until the owner unlocks it
locally and chooses the new account password. No credentials are entered, account
is created, feed qualification is granted or session is started. Existing approved
settings and prepared bootstrap remain unchanged. No tests are rerun: this step
only checks actual host/UI state and records the unchanged blocker.

## 14 December 2026 — Actual operator setup advanced to native authentication

Recheck the actual host rather than assuming the prepared setup exists. The
`netosoperator` account and its public bootstrap export are still absent;
noninteractive administrator access is unavailable. The analytics-token environment
is also absent. Open **System Settings → Users & Groups → Add User**. The actual
native authentication sheet requests the existing administrator password before
account setup can continue. No password is read or entered by the agent. No account
is created, security setting is changed, or paper session is started. The next
operator step now requires local authentication in that sheet, then creation of
the prepared **Standard** account `netosoperator`, followed by the existing
[operator-login bootstrap](paper-operator-setup.md#prepared-operator-bootstrap--one-local-administrator-step).
This is a macOS authentication requirement, not another request to approve the
already selected paper limits.

Retain the fresh discovery and source-preservation checkpoint under
`build/operator-unblock-20261214/`. Recheck official V2 full quotes as an alternative:
its generic feed-update timestamp still does not explicitly establish depth-book
update semantics; retain that distinction in the [contract checklist](provider-qualification/upstox-clock-contract.md).
No alternate source contract is invented. Improve the [capture instructions](provider-qualification/upstox-prospective-evidence.md)
with a concrete hidden local token prompt and same-terminal launch: changing an
unrelated Terminal’s environment cannot populate this already running Codex process.
The prompt reads `/dev/tty`, preventing a pasted here-document from being mistaken
for a credential, and clears the variable on shell exit. No token is requested in
chat, read from a repository file or retained by this remediation.

Documentation/shell-syntax and preservation checks are performed for this attempt;
the prior 196-test/two-interpreter result remains historical, not a new test run.
Actual feed, key isolation, independently retained heads, signed bindings and host
rehearsal remain unqualified. **Next action is local:** unlock the observed macOS
sheet, create the Standard account, choose its password locally, log into it and
run the already hash-checked bootstrap. Then integrate the resulting public export
and verify actual cross-user denial before any signing/session step. Source facts
still need authoritative clarification before executable feed adaptation. Stop on
missing/ambiguous source facts, failed isolation, incomplete signatures or uncertain
accounting. No actual preflight or paper session starts.

## 14 December 2026 — Prospective feed evidence collector implemented; earlier closeout selected

**Collection gap fixed; source qualification remains blocked.** Add the bounded,
read-only [REST collector/inspector](../tools/upstox_clock_evidence.py) for SUNPHARMA
market status, V3 full quotes and current-day minute candles. Retain exact successful
response bytes in the existing hash-chain container under a distinct schema, with
request/receipt/ingestion wall clocks and monotonic intervals. Record first-observed
closed-minute versions without backfilling later arrivals or revisions. A forming
candle or a request crossing its close cannot supply that close. Unchanged versions
retain their earlier availability. Inspection uses only responses ingested by the
specified cutoff. No executable bars/quotes are emitted or accepted by the existing
WebSocket mapper; all qualification and execution flags remain false.

**Concrete configuration defect corrected in the selected plan.** Official Upstox
[CAS status definitions](https://upstox.com/developer/api-documentation/appendix/market-status/)
place `CTS_CLOSE` around 15:15 IST for eligible securities; retained SUNPHARMA metadata
is CAS eligible. The old 15:15 liquidation / 15:20 flat schedule lacked a continuous
market buffer. The owner approves the separate [amendment](operator-paper-session-cas-amendment.json):
**liquidate at 15:05, flat before 15:10, authorization expiry 15:15 IST**. Update the
worksheet/proposal/setup guide; preserve the original review and selection bytes.
All other selected limits, including the INR 200 daily loss stop, remain unchanged.
The amended policy validates through the existing constructor and rejects orders at
the new flat deadline. Affected configuration hashes still need account binding and
signing. No schedule overrides actual CAS/unknown status or guarantees a fill.

**Verification.** On each of Python 3.14.6 and 3.12.13, **196 tests plus 4 subtests
pass**, including 41 new collector cases, existing execution quote, governed ORB,
intraday, readiness and mapper coverage. Exercise future-poison prefix invariance,
late/revised/forming candles, ingestion delay, fresh-process inspection, CAS separate
from segment status, clock divergence, tampered/truncated captures, output bounds,
HTTP refusal, redirect prevention, credential reflection and exclusive file creation.
Retain synthetic future-poison receipts explicitly labeled TEST_ONLY_SYNTHETIC.
Root Ruff lint/format (558 files), canonical architecture (zero violations), paper
mypy (91 files) and source/history secret gate pass. Full suite, packaging, frontend
and hosted CI are not rerun for this host-tool/documentation change. See the dated
[qualification receipt](qualification/2026-12-14-feed-clock-evidence/README.md).

**Actual attempt and remaining blockers.** The capture CLI refuses before creating
a file or requesting the network because `UPSTOX_ANALYTICS_TOKEN` is absent from its
environment. No credential file is read. No authenticated capture or session starts.
Current documentation still does not establish independent source book age or
prospective candle finalization/publication/adjustment guarantees. The updated
[contract checklist](provider-qualification/upstox-clock-contract.md) records the
precise provider questions; no provider message is sent. Existing five recordings
remain unchanged and unqualified. Actual operator isolation, independently retained
heads, signed account-bound configuration and host preflight/STOP/recovery remain open.

**Smallest next experiment.** Configure the analytics environment privately and use
the concrete [prospective capture command](provider-qualification/upstox-prospective-evidence.md)
before a future opening range. Retain and inspect clock/version evidence, stopping
on HTTP refusal, clock inconsistency, truncation or bounds. This diagnostic alone
cannot qualify execution. Obtain the authoritative source contract before adapting
the runtime; then replay a prospectively selected bounded input schedule through
the actual composition and measure capacity/closeout reserves before any entry.

## 14 December 2026 — SUNPHARMA configuration selected; operator bootstrap prepared

**Concrete preparation advanced; actual session still blocked.** The owner selects
**SUNPHARMA/NSE** and then approves the remaining component values in the
[review](operator-paper-configuration-review.json). Freeze that review and its SHA-256
in the [selection record](operator-paper-configuration-selection.json). Construct and
validate the explicit strategy/features, risk, sizing, broker/quote, fee, mapper/quality,
intraday, supervision and operating payloads using existing APIs, with the selected
INR 10,000 capital, INR 5,000 notional ceiling, INR 100 modeled loss, INR 200 reserve,
one entry, 2R target and opt-in INR 200 daily loss latch. The INR 500 drawdown threshold
remains a selected manual review procedure, not an invented fractional cash stop.
The approved 2-share ceiling, simulation assumptions and operating limits are in the
packet. Its component hashes omit actual account/public-key binding and **must not
be signed or used as execution authority**. The 15 December reference date is not a
scheduled or promised session; regenerate dated inputs if gates remain unresolved.

**Actual paths and instrument evidence.** Provision four empty 0700, UID 502-owned
runtime roots under Application Support/NetOS; retain path/device/inode/UID, ACL and
free-space observations. No prior permissions are changed. Download the current
public Upstox BOD master without credentials: SUNPHARMA resolves uniquely to
`NSE_EQ|INE044A01036`, lot 1. Same-key JSON tick `10.0` and current deprecated CSV
tick `0.1` corroborate **INR 0.10** for this review, rather than copying synthetic
INR 0.05 fixtures. Preserve both raw masters and retrieval/hash receipts. BOD
metadata does not establish live instrument/session status; refresh before a run.

**Signer/store preparation.** When asked to connect the reported existing signer,
the owner requests creation. Treat deployment as unestablished. Prepare a standalone
[Mac bootstrap](../tools/bootstrap_paper_operator.rb) and exact copy/hash/run steps
in the [operator setup guide](paper-operator-setup.md). It refuses the runtime UID,
root, changed effective UID, existing destinations, unsafe ancestors/ACLs and
untrusted native tools. It creates new operator-owned RSA-3072/private receipt roots
only under a separate login, publishes public metadata, and creates no grant/head.
Use system Ruby/LibreSSL with a clean environment and system-only libraries; the
initial Python approach fails the stricter executable-ancestor check because this
Mac's Xcode Python resides below group-writable `/Applications`. Keep that attempt
locally. No actual signer or retained store is created under UID 502. macOS account
creation needs **local administrator authentication** (`sudo -n true` reports a
password required); the prepared standard account is `netosoperator`. No password
or existing credential is read or requested in chat.

**Feed and capacity remain open.** Recheck current WebSocket, REST full-quotes V3
and candle documentation; response generation/start labels do not establish the
required source book and prospective finalized-minute contracts. Retain the narrow
[provider questions and acceptance checks](provider-qualification/upstox-clock-contract.md),
without repeating the already confirmed private-data permission. No provider message
is sent. The known recordings contain no qualified SUNPHARMA book/minute evidence.
Feed, risk and settlement histories each cap at 512 records: the selected 128-action
budget is a bounded rehearsal, not proof of full-day capacity. Measure the exact
prospectively selected input schedule and closeout reserves before entry; refuse
entry if it cannot fit. Do not raise caps, fabricate clocks, backfill availability
or claim a residual position is flat.

**Verification and outcome.** Both Python 3.12 and 3.14 pass **31 focused tests**
(10 bootstrap faults/permissions/key-signature cases plus 21 readiness cases).
Correct a test ACL fixture that used a numeric UID unsupported by macOS `chmod`;
make the existing capital regression explicitly retain unknown risk instead of
depending on the evolving worksheet. Runtime-UID refusal performs no creation.
Root Ruff lint/format and architecture pass; Ruby syntax and source/history secret
gates pass. No new full-suite, installed-build, frontend or hosted qualification is
claimed. The actual diagnostic still exits **2**, with **four roots present** and
**nine missing identity/key/retained-head/deployment worksheet fields**, down from
33. Selected component values are not an actual account-bound preflight or grant.
See [dated qualification](qualification/2026-12-14-operator-feed/README.md).

**Next required experiment.** Complete the single local account/login/bootstrap
step in the guide, then verify actual cross-user private-key denial and protected
receipt ownership, bind/sign fresh components with the real public key, retain
independent heads and run intended-host preflight/STOP/recovery. Source-clock
guarantees and a qualified opening-range capture must precede any entry. Stop on
unknown clocks/authority/capacity, incomplete evidence or uncertain accounting/flatness.
Preserve all 68 original artifacts, five captures, previous qualification records,
index and frozen ADR-72 branch/export. No actual grant, account history, monitor,
paper session, order, publication or economic qualification; Phase 3 remains partial.

## 14 December 2026, 10:28 IST — Requested live-market paper start: blocked before launch

The owner asks to try an internal paper session today if ready. Check actual UTC time
and the [NSE equity schedule](https://www.nseindia.in/static/market-data/market-timings)
and [2026 trading-holiday circular](https://nsearchives.nseindia.com/content/circulars/CMTR71775.pdf).
The 10:28 IST observation falls inside the published regular trading window on a date
not listed as a holiday. This is a schedule check, not authenticated per-instrument feed
or exchange-status evidence.

Run a fresh read-only readiness diagnostic against the actual checkout and known captures.
It exits **2 (blocked)**: five recordings still yield **zero qualified source book times
and zero qualified finalized minutes**; all four candidate operator roots are absent and
**33 concrete component/deployment fields** remain missing. The owner-confirmed private-data
permission, INR 10,000 capital and seven selected numeric limits remain recognized. The
RELIANCE key is a diagnostic mapping only, not a newly selected trading instrument.

There is no actual bound risk/sizing/strategy/fee/session bundle, operator public-key/control
and account mapping, independent retained heads or completed intended-host preflight.
The tested INR 200 rule needs explicit binding in that actual configuration. A running
market and passing synthetic tests cannot supply these missing source/operating facts.
No `PaperDispatcher` is constructed, actual session or bound operator preflight is started,
provider credential is read, provider API is authenticated, or order/fill journal is created.
Do not substitute manufactured bars or time-shift the opening range into today's session.

Retain the new diagnostic, checkpoint and compact outcome in
`build/paper-start-readiness-20261214/`. Prior tests remain their original engineering
evidence; this documentation-only attempt adds no new suite/market qualification. Next:
resolve the two source clock guarantees in the [first-session packet](paper-first-session-rehearsal.md),
pin the actual instrument/fee/session/operating components, provision the operator-owned
bindings/retained heads, then run actual bound preflight/rehearsal. Stop on unresolved
clocks/authority or uncertain accounting/flatness. No actual paper session has run.

## 14 December 2026 — Governed daily-loss stop (ADR-73)

**Scoped engineering remediation complete.** Implement the owner's selected INR 200 stop
as an explicit signed `CapturedOrb15Policy(execution=True, daily_loss_limit=Decimal("200"))`.
Fix the baseline to signed starting virtual cash for the single dated intraday session.
Include actual booked fees and mark held shares at an eligible adverse bid less an unbooked
standalone exit-fee estimate. At or above the threshold, latch until session end, cancel
entry remainders and request ordinary risk/sizing-derived later-book exits. Rebounds,
duplicates and flattening cannot reset it. Gaps/failed exits can exceed INR 200; never
invent a fill or report residual positions as flat. See [contract](daily-loss-stop.md).

**Governance and evidence.** Bind the limit/implementation to configuration and strategy
identity; removal/relaxation cannot reuse old authority. Retain the observation/latch in
existing risk valuations and action memory. Fresh-process recovery replays original broker
cash/fills/fees and feed prefixes, rederives every daily observation and rejects omitted,
changed or reset fields, even after re-chaining. Account receipts recognize the bounded
daily cancellation action; semantic reconstruction permits only BUY cancellation under a
derived halt. STOP, ordinary risk/rate/quantity limits, independent supervision, operating
budgets and truthful session closeout remain binding. No new journal, dependency or grant.
Legacy policies without this explicit option do not enforce this daily-loss contract.

**Acceptance and corrections.** Add **28 synthetic daily-loss cases** plus one full
supervised INR 10,000 scenario: exact 199.99/200/200.01 boundaries, fees, partial fills,
later-book exits, rebound/duplicates, gap accounting, unusable books, STOP, changed/omitted
limits, failed commits, fresh-process recovery and re-chained tampering. Initial tests find
a missing account-action allowlist entry; add it and verify the composed path. Correct
synthetic missing-clock/Decimal fixtures and strengthen coherent changed-binding probes.
The new supervised scenario uses 42 counted operating actions and truthfully retains six
shares after a partial exit; it is engineering evidence, not an actual operator session.

**Verification.** Python 3.14 passes the full configured suite: **2,683 passed, 115 subtests**,
with seven installed-artifact cases skipped in that ordinary run and **all seven separately
passing** against a fresh locked-runtime installation of the wheel built from the new sdist.
Python 3.12 passes **102 focused regression tests**. Root Ruff lint/format, architecture and
the 91-file blocking typing scope pass. No frontend rerun or hosted run is claimed. See
[dated qualification](qualification/2026-12-14-daily-loss/README.md) and
[summary](qualification/2026-12-14-daily-loss/summary.json); full receipts, earlier failed
attempts, TEST-ONLY roots and preservation checkpoint: `build/daily-loss-qualification-20261214/`.

**Next actual experiment.** Bind the selected limits and remaining instrument/fee/session/
operating inputs, establish both provider clock guarantees and retain a qualified regular
session, then run actual bound preflight/host rehearsal. INR 500 drawdown-review procedure,
host/keys/retained heads, hosted CI and credential rotation remain open. Stop on unknown
clocks/authority, incomplete evidence, risk refusal or uncertain accounting/flatness. Original
68 artifacts, five captures, prior qualification records, index and frozen ADR-72 handoff
remain unchanged. No actual paper session, publication, promotion or economic qualification;
audit/Phase 3 remain PARTIALLY COMPLETE. This closes the earlier daily-rule omission only
for the explicit new contract.

## 14 December 2026 — Owner-selected paper limits and usable planning worksheet

**Operator preparation advanced.** The owner explicitly approves these choices for the
INR 10,000 virtual account: maximum position INR 5,000; modeled trade loss budget INR 100;
cash reserve INR 200; one entry/session; 2R target; daily loss stop INR 200; drawdown review
INR 500. Move these seven fields into `owner_confirmed.paper_settings` in the
[selection record](operator-paper-session-proposal.json), separate from still-unapproved
instrument, cost/slippage, session-cutoff and storage proposals. Record confirmed initial
capital in the [worksheet](operator-paper-session-inputs.example.json). These are owner
choices, not signed component configuration or proof of enforcement; do not silently turn
the drawdown review amount into an automatic fractional halt.

**A real preparation defect fixed.** Filling the known capital in the worksheet reproduces
`ValueError: list.remove(x): x not in list` in the readiness diagnostic. Remove the capital
from the missing-input list only when present. Cover both legacy-null and completed-capital
worksheets, preserving read-only behavior, the missing concrete risk configuration and all
execution refusals. The report now separates selected limits from unapproved proposals.

**Status reconciliation.** Update both planning records and current provider/preflight/audit
entry points to reflect the existing narrow private-data permission confirmation. Preserve
dated historical results and their pending statuses. The current first-session table records
the new selections without claiming that clocks, operating bounds, keys, retained heads or
an actual operator rehearsal have been qualified.

**Newly concrete enforcement gap.** Map selected limits to existing entry/bracket fields
in the packet. The current captured ORB composition has no dedicated cash-denominated daily
loss policy for the selected INR 200 stop. Its range-low bracket and fractional peak-drawdown
guard do not establish that daily rule. This remains implementation work, with explicit
baseline/fee-inclusive valuation, threshold latch, entry cancellation and recovery semantics
to qualify. The INR 500 drawdown review also needs an operator procedure, not an invented
automatic percentage halt. Do not claim all selected limits are implemented.

**Verification.** Both Python 3.12 and 3.14 pass **21 focused readiness tests**. Root Ruff
lint/format, architecture and source/history secret gates pass. Preserve all 68 original
artifacts, five captures, earlier qualification records, index and frozen ADR-72 branch/export.
The updated actual diagnostic writes a fresh report, exits 2 as designed,
records all seven selections and owner-confirmed data permission, and retains **33** missing
component/deployment fields. No full suite, installed rebuild or hosted run is claimed.
Retain the reproduced failure, checkpoint and checks in
`build/operator-review-qualification-20261214/`. No actual paper start, provider
authentication/message, root/key provisioning, grant, publication or economic result.

**Next local target:** implement/qualify the governed INR 200 daily-loss rule while provider
clock clarification is pending. Then bind the remaining concrete components/operating bounds
and rehearse them. Actual market work still needs both clock guarantees and pinned
instrument/session metadata. Stop on unknown clocks/authority, risk refusal, fabricated
exits or uncertain accounting/flatness. Preserve original evidence/index/frozen ADR-72 handoff.

## 14 December 2026 — Clock-qualified session replay attempt

**Actual replay blocked; reference replay complete.** Recheck the five retained recordings:
all hashes match 11 December. Three contain transport events only; the fourth has two
frames, one UNKNOWN-session quote, no source book times and no qualified finalized minutes.
The appended probe still has a sequence/time regression. Do not invent clocks/finalization,
reorder old evidence or promote embedded candles into completed-minute execution inputs.

**Permission status advanced.** The owner explicitly confirms Upstox capture/retention/
replay permission for private research and paper trading. Persist the narrow
[owner confirmation](private-data-use-confirmation.json), without claiming independent
review of the underlying terms/reply. The diagnostic now accepts this hashed record,
clears only its pending-permission reason and preserves all clock/operator refusals.
Missing/malformed, expanded, symlinked or changed records cannot qualify a source or grant
execution. The confirmation grants no risk settings, operator authority or redistribution.

**Retained engineering replay.** Freeze four manufactured canonical inputs/configuration
before evaluating outcomes. Valid paired future-candle inputs pass the existing comparison
CLI (three artifacts each) and both existing harnesses (**12 complete, flat arm runs**).
Six cross-input prefixes match despite changing future OHLCV: trading arms decide at second
**962**, fill at **963**, and see the changed minute only from **1020**. Retain per-fill
book/availability receipts. Early candle publication and missing book time each make the
CLI refuse with exit 2 and suppress comparisons. All reference reports remain explicitly
SYNTHETIC_ENGINEERING/NOT_ESTABLISHED with execution/operating/profitability flags false.
These are not actual-feed, actual-operator or economic qualification.

**Verification.** Both Python 3.12 and 3.14 pass **63 focused tests**; root Ruff lint/format
pass. No new full suite, package rebuild, frontend or hosted run is claimed. Preserve all
68 original artifacts, five captures, prior qualification history, original index and
frozen ADR-72 branch/export. [Dated record](qualification/2026-12-14-clock-replay/README.md)
and [summary](qualification/2026-12-14-clock-replay/summary.json); full local receipts,
frozen hashes, refusals and preservation proof: `build/clock-replay-qualification-20261214/`.

**Next actual experiment.** Obtain the two remaining book-clock and candle-finalization
answers in the updated [first-session packet](paper-first-session-rehearsal.md), then
capture a pinned permitted regular-market session. Public source docs still distinguish
last-trade/tick receipt clocks and start-labelled candles without resolving these specific
guarantees. No provider message has been sent. All 33 operator inputs/four roots remain
unprovisioned; approved bound preflight/rehearsal is still required. Stop on ambiguous
clocks, future visibility, replayed liquidity, risk refusal, uncertain accounting/flatness.
No actual paper session or promotion; audit/Phase 3 remain PARTIALLY COMPLETE.

## 14 December 2026 — Blind candle backtesting requirement

**Scoped requirement verified and regression coverage added.** The owner accepts the
inspiration additions only within the original research/paper-trading target, and requires
that trading decisions cannot know the unfinished candle's final close. The existing
intraday replay already enforces completion/availability and later-book execution through
both public harnesses. No new runtime causality defect is reproduced; preserve its policy.
See [blind backtesting contract](blind-backtesting.md).

Add **14 synthetic cases** across research and pipeline paths. Change a forming candle's
future high/low/close/volume (close 90 versus 150) and require identical earlier snapshots,
features, candidates and actual fills. Include a fill while that candle is forming and
legitimate divergence at publication. Verify immediate/delayed publication, close-based
signals followed by strictly later book fills, and early/unknown-publication refusal.
A deliberate in-memory availability bypass makes all **four** prefix cases fail as
expected. The canary process restores its method; no runtime source is modified.

**Verification.** Python 3.14 and 3.12 each pass **291 targeted tests/seven subtests**,
including all 14 new cases and the existing intraday, ORB, look-ahead and Slice 9 checks.
Root Ruff lint/format pass (**544 inputs**). Initial two overlong test lines are formatted
before final verification. No full suite, frontend rerun, installed rebuild or hosted run
is claimed for this test/documentation increment. Dated record:
[qualification](qualification/2026-12-14-blind-backtesting/README.md); logs/checkpoint/canary
and final preservation evidence: `build/blind-backtest-qualification-20261214/`.

**Limits and next experiment.** Legacy event-time-only replay still reports UNVERIFIABLE;
these tests do not certify unknown candle clocks. Model training/memorized historical
outcomes and untouched holdouts require separate checks; no AI/MCP execution is connected.
Next: a permitted, clock-qualified replay with settings fixed before outcomes are viewed.
Stop on ambiguous clocks, changed earlier decisions, earlier/same-cycle fills or uncertain
accounting/flatness. No paper activation or economic qualification. Actual feed/operator
and hosted-CI approval gates remain open. The frozen ADR-72 commit/export and original
index/evidence stay intact; the new tests/docs are outside that frozen handoff.

## 14 December 2026 — Owner inspiration references

Reviewed the four owner-supplied Instagram captions and representative visible frames.
Record a concrete [reference/design brief](project-inspiration-2026-12-14.md) for modular
research tools, hypothesis-focused backtesting, a sourced market brief and comparable
paper-strategy results. Reuse the existing Command Centre, paired ORB comparison and trial
records. The first proposed increment is a read-only experiment comparison view; the
first paper session gains no new prerequisite from these ideas.

**Reference intake only:** no new feature, dependency, strategy, session policy or paper
qualification. Hosted CI/public-publication approval and actual permitted feed/approved
operator rehearsal remain open. The prepared ADR-72 commit/export are unchanged; this
new documentation is outside that frozen handoff. No push, PR or paper activation.

## 12 December 2026 — Hosted CI qualification handoff (ADR-72)

**Local handoff prepared; hosted qualification remains unfinished.** Preserve dirty
ADR-67–71 work on HEAD `cf074f9`, both original staged checker deletions and original
artifacts/captures/qualification records. Read-only GitHub access works outside the
sandbox; its initial authentication failure is not evidence of revoked credentials.
`YRB19/NetOS` is **public**. Baseline main CI fails lint; its successful old distribution
run does not qualify this unpublished remediation. Prepare isolated local branch
`codex/hosted-ci-qualification-20261212` and a draft PR packet. Public push/PR requires
explicit owner authorization. No push, PR, merge or actual paper session has occurred.

**Concrete omission fixed.** npm passes 43 tests while silently omitting all four
market-observation cases. Select every `tests/*.test.mjs` file and add an independent
Node 24 CI job: read-only contents, nonpersistent checkout credentials, verified/pinned
setup-node v7, no dependency install/build/cache. Update active developer commands.
No application Python, financial/authority policy or approved operator settings change.

**Local verification.** Corrected npm passes **47 tests** on both installed Node 20.20.2
and isolated official Node **24.11.1**, the latter on the prepared worktree. Verify the
runtime's official archive SHA-256 before execution; leave global Node and project venv
unchanged. The isolated tree passes root Ruff lint/format (**542 inputs**), configured
mypy (**91 files**), canonical architecture (**zero violations**), **ten** stdlib boundary
poisons, lock drift check, all **18** actual-scanner regressions, all three workflow YAML
parses and whitespace checks. This does not establish Ubuntu/action or hosted execution.
No new full Python suite or wheel/sdist rebuild: all **271 application source hashes**
match the prior ADR-71 qualification; its full-suite result remains historical evidence.

**Preservation and handoff.** All **68** original artifacts, **five** raw captures,
earlier qualification records, preceding source ZIP and original main index stay intact.
Of **628** checkpoint source/config/report files, **618** remain identical and **ten**
change deliberately. Apply the cumulative source delta in the isolated worktree, retain
all prior payload paths and five required deletions; exclude credentials, captures,
original artifacts, historical reviews and probe configuration/report/environment data.
Final source/history/export scans and exact local commit/archive/hash proof follow
assembly in `build/hosted-ci-qualification-20261212/`. Dated record:
[hosted CI handoff](qualification/2026-12-12-hosted-ci/README.md).

**Next mechanical experiment:** after explicit public-publication authorization, push
only the prepared branch and open a draft PR. Require CI, installed-distribution and
secret-hygiene workflows to pass on its exact source revision. Stop on source drift,
secret findings, failures or missing/skipped required checks; do not merge or deploy.
Actual permitted feed/operator rehearsal, credential rotation and operating/economic
qualification remain open. Phase 3/audit remain **PARTIALLY COMPLETE**; no paper activation.
Next operating experiment remains permitted finalized-bar/book capture and approved
intended-host rehearsal; stop on unknown rights/clocks/authority or uncertain accounting
or flatness.

## 12 December 2026 — Global lint/format baseline (ADR-71)

**Scoped engineering item implemented and locally qualified.** Preserve dirty ADR-67–70
work on HEAD `cf074f9`, both staged checker deletions and original evidence. Initial root
Ruff reports **1,703 findings** (1,576 E501) and **87 unformatted files**. Final configured
`ruff check .` and `ruff format --check .` pass, with **541 formatter inputs** after the
new contract/record. Keep the **100-column/Python 3.12 policy and E/F/I/UP/B rules**; no new
exclusions, disabled errors or suppressions. Existing blocking CI steps now have a locally
clean baseline; hosted execution remains unperformed.

**Implementation and bounds.** Apply automatic import modernization/sorting and formatting,
remove 553 formatting-only markers, and wrap comments/string source while retaining literal
values. Preserve all 34 originally unused imported bindings plus the timezone binding made
unused by modernization. Remove two obsolete E731 comments inside converted test helpers.
Review remaining warnings individually: explicit strict=False retains zip truncation;
unused local renames retain evaluation; test aliases/helpers/defaults become explicit;
three tests require FrozenInstanceError or actual registry ValueError. The immediate
no-order helper binds current loop time; the ICICI handler loses a dead URI guard while
actual Upstox redaction remains. No reproduced deferred-use or financial defect is claimed.
See [contract](lint-baseline.md).

All **172** changed Python files match checkpoint ASTs under the documented imports/aliases,
timeout tuples, truncating zip, captured-time/helper/default, dead-guard and test-exception
normalizations, including literal values. The operator-preflight example also has an
identical AST. This bounded evidence does not prove import-order effects, reflection or
all possible inputs; runtime and installed-artifact checks remain separate. All **428**
Python source hashes are pinned before the full run. No source edits occur during it.

**Verification.** Python 3.14 full configured suite: **2,629 passed, seven artifact-lane
skips, 115 subtests, 571.38 seconds**. Focused Python 3.12: **215 passed/34 subtests**.
Both boundary interpreters pass the configured **91-file mypy** check, alias-identity checks
and all **eight actual Ruff canaries** together (clean/undefined/overlong/unformatted).
Fresh sdist/wheel and 3.12/3.14 installations each pass **pip check and all seven artifact
cases**. Frontend **47**, canonical architecture **zero violations**, dependency lock,
root lint/format and whitespace checks pass. The independent probe runs separately:
**30 pass/one absent-operator-report skip** on each boundary interpreter. Dotenv is absent
and explicitly disabled; no provider/account calls, credential reads or environment sync.
No new full 3.12/3.13 or hosted CI run is claimed.

**Failed attempts retained.** Static/structural checks catch an accidental test enum alias
collision, wrong unused local and four docstring trailing-space differences; correct before
freezing. Initial narrow KeyError expectations fail two tests because the registry wraps
it as ValueError; correct and repeat the 215-case focused run. Initial probe invocation has
four import-path collection errors; repeat separately with its required PYTHONPATH.
Detailed failed/intermediate logs remain in the ignored qualification tree.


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

**Preservation and delivery.** Of **624** checkpoint source/report/config files, **441**
remain identical and **183** intentionally change; none are removed this increment.
Of **271** application payloads, **160** remain identical and **111** carry reviewed style/
warning corrections. Preserve all **68** artifacts, **five** raw captures, original
qualification/review records and the preceding archive (SHA-256
`4fd1417864a4894d613eb8be7f1dd92e84fc1c75b649a07d9c24f3aa293ff566`).
Dated record: `docs/qualification/2026-12-12-lint-baseline/`; detailed logs/builds, final
source/history/export scan and delivery proof: `build/lint-qualification-20261212/`.
Cumulative source-only delta: `build/netos-remediation-4d3caf7-lint-baseline-20261212.zip`,
preserving all **192** preceding payload paths and five required deletions. Only reviewed
probe Python source may join this delta; application distributions still exclude it.
Credentials, probe reports/config/environments, raw captures, original artifacts and
historical reviews remain excluded. Final hashes/scan verdict follow assembly in ignored
build evidence. No commit/tag or project-venv synchronization.

**Still open.** Hosted CI, credential rotation/revocation and actual qualified feed,
approved operator/operating and economic evidence. No actual paper session or promotion.
Changed sources need newly approved component bindings; never rewrite historical ones.
Audit/Phase 3 remain **PARTIALLY COMPLETE**.

**Smallest next operating experiment:** permitted prospective finalized-bar/book capture,
then an approved intended-host rehearsal. Stop on unknown rights, clocks/finalization,
authority, accounting/reconciliation or unconfirmed flatness.

## 12 December 2026 — Wider blocking paper-core typing (ADR-70)

**Scoped engineering item implemented and locally qualified.** Preserve the dirty
ADR-67/68/69 work on HEAD `cf074f9`, both staged wrapper deletions and retained evidence.
Close the mechanical “widen mypy and make it blocking” item. `mypy-paper.ini` selects
**91 domain/shared/markets/risk_execution/governance files**, checks unannotated bodies
and missing imports, and retains unused-ignore detection. The prior 47-file invocation
was advisory. Add an independent blocking Python 3.12/3.13/3.14 CI matrix with locked tools;
replace the old advisory command as well. Hosted execution remains unperformed.

**Implementation.** Resolve **54 initial type errors across ten modules** using explicit
state/container and broker-status types, private journal TypedDicts, distinct local names
and ten narrow casts after existing validation facts. Remove two obsolete ignores; no
new ignores, disabled error codes or source exclusions. These are typing/inference gaps,
not 54 reproduced trading defects. Preserve journal fields, arithmetic, financial limits,
policy versions and runtime authority/ownership/fill/quote validation. Gradual Any boundaries
and unannotated signatures remain; this is not full-repository strict coverage.

**Verification.** Both locked Python 3.12.13/3.14.6 environments pass the configured
**91-file** type check and **144 focused tests/five subtests** each. Six actual-checker
cases prove clean source and reject bad quantities inside unannotated bodies in every
selected family. Final Python 3.14 full suite: **2,629 passed, seven artifact-lane skips,
115 subtests, 525.80 seconds**. Fresh wheel/sdist and separate 3.12/3.14 installations
each pass **pip check and all seven installed-artifact cases**. Frontend **47**, canonical
import isolation, unchanged lock contract, CI YAML parsing, six-file scoped lint and
11-file formatting pass. All ten changed modules match pre-change normalized ASTs under
the documented typing/local-alias/equivalent-module-guard normalizations; this is bounded
structural evidence, not an all-input runtime proof. Changed-module lint retains 76 E501
and one inherited UP035 finding, removes two import-order findings and adds no code-count
increase. Global Ruff debt remains open.

**Failed attempts retained.** Correct an initial nonexistent Fill import and scoped
import/format findings. The first full run reports 2,628 passes/one duplicate-private-class
failure; give account/execution TypedDicts distinct names. The existing uniqueness
regression and all six gate cases then pass. A new overlong cast line is wrapped with
identical AST; rebuild distributions. Editing that source during the second full run
invalidates the strategy’s cached signed-policy binding: 2,628 pass/one correct binding
refusal in the STOP case. Its isolated frozen-source rerun passes. Preserve both failed
runs; the final clean full suite succeeds with all 271 application source hashes pinned. Runtime
AST equality never overrides source-bound authority. Do not reinterpret failures as passes.

**Preservation and delivery.** Of **617** checkpoint files, **598** remain identical and
**19** are intentionally updated; none are removed this increment. Of **271** application
payloads, **261** remain identical; ten carry reviewed typing/narrowing changes. All **68**
artifacts, **five** raw captures and original qualification files remain byte-identical.
The preceding archive remains SHA-256
`33bf00b905ff0413bdb064c4f2ff07bdb3dcbb2a91c4cbe1e176d4d349992b7e`.
Dated record: `docs/qualification/2026-12-12-blocking-typing/`; local logs/builds and final
source/history/export gate reports: `build/typing-qualification-20261212/`. Cumulative
source-only delta: `build/netos-remediation-4d3caf7-blocking-typing-20261212.zip`, preserving
all 179 preceding payload paths and five required deletions. Final delivery hashes and
scan verdict are recorded after assembly in ignored build evidence. No commit/tag,
project-venv sync, new dependency versions or original-artifact rewrite.

**Still open.** Global lint/format, hosted CI, credential rotation/revocation and actual
qualified feed/operator/economic evidence. No actual paper session, provider login,
operator provisioning or capital use. Changed sources need new approved artifact bindings.
Audit/Phase 3 remain **PARTIALLY COMPLETE**.

**Smallest next operating experiment:** permitted prospective finalized-bar/book capture,
then an approved intended-host rehearsal. Stop on unknown rights, clocks/finalization,
authority, reconciliation/accounting or unconfirmed flatness.

## 12 December 2026 — One architecture checker (ADR-69)

**Scoped engineering item implemented and locally qualified.** Resume on HEAD `cf074f9`,
preserving the dirty ADR-67/68 work and checkpointing **613** source/report/config files,
**68** local artifacts, **five** raw captures and the verified preceding archive. Advance
the independent mechanical “one import checker” item while actual feed/operator and
credential-rotation gates remain open. All three prior commands already share engines;
remove duplicate entry points rather than claim three independent rule implementations.

**Implemented.** One API, `shared.arch_lint.api.check_import_graph`, composes rules and
cycles; one command, `python -m shared.arch_lint.cli [ROOT]`, is used by active tests,
README/developer instructions, current documentation and CI. Remove both legacy wrappers
with `git rm` (only those deletions are staged; preceding dirty work remains unstaged).
Add an independent dependency-free CI job running the canonical command and actual
unittest forbidden-import poisons. Historical invocation records stay unchanged.

**Reproductions and corrections.** Reconstruct all three old commands from HEAD bytes
matching the checkpoint. Clean/forbidden/cycle verdicts and output remain identical.
The suspected default-root error is disproved; the default already works. The real
missing-root defect returns exit 0 / PASSED in all three old commands. Ten initial CLI
regressions produce **six failures/four passes** before the fix. Require an existing
root and eligible recognized plane source; malformed/unreadable inputs and extra arguments
return error 2, violations/cycles return 1, valid clean scopes return 0.

Installed probes reveal a second false clean: absolute-parent exclusions hide requested
source under `build`, `.venv` or `node_modules`. Four more regressions fail before repair.
Apply the same exclusion names relative to the requested root; only excluded source cannot
prove a clean scope. All three old commands reproduce the ancestor defect; final command
detects the planted imports. Rule definitions remain byte-identical; graph AST except its
usage docstring is unchanged. The scanner changes only the exclusion-path predicate.

**Verification.** Final configured Python 3.14 full suite: **2,623 passed, seven artifact-lane
skips, 115 subtests, 519.04 seconds**. Focused boundary/poison suites: **69 tests and 38
subtests** on each of Python 3.12.13 and 3.14.6, including all **14** new CLI scope cases.
Independent stdlib lane: **10** tests. Fresh wheel/sdist built with the existing locked
backend; fresh 3.12/3.14 environments each pass **pip check, seven installed-artifact
checks and six isolated CLI scenarios**, including the formerly false-clean build path.
Frontend **47**, mypy **47 source files**, six-file scoped Ruff lint/format, CI YAML parsing
and whitespace checks pass. Source/history and built wheel/sdist secret scans pass; final
cumulative bundle/source scan is retained in `final-gate.json` after assembly.

Initial scoped formatting is corrected. The first 3.12 offline install lacks matching
platform wheels; download using the unchanged hash lock and repeat in fresh environments.
Initial 3.14 artifact tests pass but its separate CLI poison fails; do not accept that
attempt. Interrupt the first full suite after discovering the scope defect and rerun
against the final repair. Preserve failed/interrupted evidence in the ignored build tree.

**Preservation and delivery.** Of **270** prior application payloads, **267** remain identical;
only checker exclusion scope, CLI and graph usage text change, plus one new API module.
Financial/risk/sizing/order/fee and UI policy stay intact. All **68** local artifacts,
**five** raw recordings and prior qualification files remain byte-identical. Of **613**
checkpoint files, **591** remain identical, **20** are intentionally updated and the two
wrappers removed. The preceding archive remains SHA-256
`22d32b26bb3b7cf179b84673d11d643b074e53aff0b4e0e31e61905169f58c37`.
Dated record: `docs/qualification/2026-12-12-one-checker/`; detailed logs/installations,
redacted scans and delivery hashes: `build/checker-qualification-20261212/`. Cumulative
source-only delta: `build/netos-remediation-4d3caf7-one-checker-20261212.zip`; preserve all
**161** prior payload paths and list **five** deletions (three historical console paths
plus both checker wrappers). Exclude credentials, raw captures, original artifacts,
environments, scanner binaries and historical reviews. No commit or tag is created.

**Still open.** The separate lint/format baseline starts at **1,705 findings/87 unformatted
files**; broader blocking typing and hosted CI qualification remain unfinished. No new full
3.12/3.13 run, vulnerability scan, credential rotation/revocation, provider authentication,
operator provisioning, actual paper session or economic qualification is claimed. Changed
component sources require new approved bound artifacts; never rewrite retained ones.
Actual permitted book/finalized-bar evidence and approved operator setup/retention remain
missing. Audit/Phase 3 remain **PARTIALLY COMPLETE**.

**Smallest next operating experiment:** permitted prospective book/finalized-minute capture,
then an approved intended-host rehearsal with explicit bounds. Stop on unknown rights,
clocks/finalization, authority, reconciliation or unconfirmed flatness.

## 12 December 2026 — Secret and export hygiene (ADR-68)

**Scoped engineering item implemented and locally qualified.** Resume on HEAD `cf074f9`,
preserving the preceding dirty ADR-67 dependency/storage work. Add version/archive/binary
SHA-256-pinned Gitleaks 8.30.1 for Mac arm64 and Linux x64, an explicit official acquisition
command and an offline gate. Scan nonignored tracked/untracked source, all reachable Git
patches including merge resolutions, and supplied source ZIP/wheel/sdist members. Refuse
unverifiable binaries, shallow history, unsafe exports, changed inputs and tool/report errors.
Reports contain metadata/hashes only; never print matched values or captured tool output.
No project runtime dependency, financial policy, authority or UI change.

**Detection and refinements.** Initial default source/history scans each report 59 reviewed
noncredentials: SHA digests, deterministic console order IDs and two literal fake-key tests.
Preserve their bytes and add only path-plus-complete-line exceptions to the generic rule;
all default rules remain enabled. Add provider-assignment/authenticated-feed-URL rules.
Fix newline consumption across empty assignments and prove the regression. Include merge
parent diffs and verify a merge-only secret remains detectable after deletion. Inline
allow comments and ignore-file/environment overrides cannot suppress the explicit gate.
Initial scoped formatting and YAML command-scalar failures are corrected and rechecked;
failed attempts remain outside accepted clean evidence.

**Verification.** Configured Python 3.14 full suite: **2,609 passed, seven artifact-lane
skips, 115 subtests, 517.39 seconds**. Final scanner refinements are covered by separate
focused reruns: **18 cases pass on each of Python 3.12.13 and 3.14.6**, including historical
and merge-only secrets, provider URLs, private keys, exception paths, poisoned exports,
ignored credential preservation, unsafe paths, inline suppression, shallow history and
checksum/tool failure. Three additional default-rule canaries in existing exception files
are detected and redacted. Fresh official acquisition verifies both archive and executable.

Previous cumulative source ZIP and previous wheel/sdist pass scanning. Rebuild a fresh
sdist/wheel, install using retained hash-checked runtime wheels in a fresh 3.14 environment:
**pip check and all seven installed-artifact cases pass**, as do artifact scans. Frontend
**47**, import isolation **zero violations**, mypy **46 source files**, scoped Ruff
lint/format and both workflow YAML parses pass. Security CI is independent of inherited
static debt; distribution CI scans its built artifacts. Hosted CI has not been executed.

**Preservation and delivery.** All **270** starting application payloads, **68** local
artifacts, **five** raw captures and prior qualification records remain identical. Of
**603** checkpoint source/report/config files, only nine documentation/CI files change;
**594** remain identical. The preceding archive's SHA-256 remains
`850b1904c94d9fed2f765869854757d378fb270b8cc3ad224d2230e6c3642818`.
Dated evidence: `docs/qualification/2026-12-12-secret-hygiene/`; detailed redacted scans,
logs, isolated installs and delivery hashes: `build/secret-hygiene-qualification-20261212/`.
The cumulative source-only bundle is `build/netos-remediation-4d3caf7-secret-hygiene-20261212.zip`,
with all preceding payload paths and the three historical legacy deletion instructions.
The first assembled bundle flags three manifest hashes beside paths containing “secret”.
Confirm each is a SHA-256 digest and use explicit path/hash records in manifest schema v2;
keep scanner rules unchanged. Retain the failed candidate/report separately. Final
source/history/bundle scan is retained as `final-gate.json` after reassembling it.
Exclude scanner binaries, credentials, raw captures, local artifacts, environments and reviews.

**Still open.** Credential rotation/revocation from the historical exposure is unverified;
a pattern scan does not close that task. No vulnerability scan, hosted CI qualification,
new full 3.12/3.13 repeat, global lint cleanup or expanded typing is claimed. Actual permitted
book/finalized-bar evidence and approved operator roots/config/key/retained heads remain
missing. No provider authentication, operator provisioning, real paper session, capital use,
promotion or economic qualification. Audit/Phase 3 remain **PARTIALLY COMPLETE**.

**Smallest next operating experiment:** permitted prospective book/finalized-minute capture,
then approved intended-host rehearsal with explicit bounds. Stop on unknown source rights,
clock/finalization, authority, accounting or unconfirmed flatness. Independent next mechanical
items are the retained lint/format baseline, broader typing and checker consolidation.

## 12 December 2026 — Reproducible dependencies and Python support (ADR-67)

Continue on clean HEAD `cf074f9` after the previous feed/operator increment was committed
externally. Implementation begins 11 December; final verification finishes 12 December.
Checkpoint 591 tracked source/report/config files (reviews excluded) and 68 local artifacts.
Actual feed/operator inputs remain external gates; close the next independent mechanical
item without inventing source evidence, settings approval or authority.

**Implemented.** Bound supported CPython to 3.12–3.14, default 3.14. Pin existing runtime/dev
versions and the previously exercised build backend/tools. Add three universal SHA-256 pip
profiles, a stdlib-only offline input/lock drift guard and explicit uv 0.11.25 regeneration.
Keep runtime versions identical in dev; shared build/dev dependencies agree. CI installs
hashed third-party wheels before a no-dependency local project install. Builds use locked
tools without a separate unpinned backend resolver. Independent test and distribution
matrices cover all three declared minors despite inherited static debt. Packaging checks
now verify Python metadata and the exact installed runtime closure.

**Failures and interruption.** Initial scoped lint finds an unused import; remove it and
format the packaging assertion. YAML parsing catches plain command scalars containing
`:all:`; change to block scalars and reparse both workflows. The first offline 3.12 runtime
attempt has only a 3.14 charset-normalizer wheel; add the hashed 3.12 ABI wheel and repeat.
Temporary environments/logs/archives then disappear across the interruption; no passing
claim is made for interrupted full suites. Retain source changes and reconstruct the clean
start from HEAD. Recheck all existing application/artifact/raw hashes. A relocated 3.14
launcher cannot bootstrap its stdlib; retain that failure and use intact Homebrew 3.14.6.
Repeat final checks in ignored persistent `build/dependency-qualification-20261212/`.

**Portable storage defect fixed.** The first recreated 3.14 full suite passes, but 3.12
has one failure: the existing 10,000-record memory regression uses 26,488,602 transient
bytes against its unchanged 8 MiB bound. Replace complete-output `json.dumps` with encoder
chunks consumed by the existing temporary-file writer. Preserve exact sorted/indent-1
bytes, finite-number refusal, fsync/atomic replacement and failed-encoding cleanup.
All **38 storage/restart/dependency regressions** pass on each interpreter. A separate
exact-byte measurement observes 68,416 bytes (3.12) and 195,424 bytes (3.14), both below
the unchanged 8 MiB limit. Rebuild the
wheel and repeat both complete suites from the final shared-helper source.

**Final evidence.** Fresh locked CPython **3.12.13**: 2,591 passed, 7 artifact-lane skips and 115 subtests / 561.48 seconds.
Fresh locked CPython **3.14.6**: 2,591 passed, 7 artifact-lane skips and 115 subtests / 528.88 seconds.
All **14 new drift/refusal cases** and **seven installed-artifact cases** pass on each
min/max environment; all four dev/runtime environments and both installed wheels pass
`pip check`. Pip refuses deliberately corrupt hashes before installation, and wheel
installation dry runs refuse 3.11/3.15 through `Requires-Python`. Pinned regeneration
reproduces all three locks/record bytes. Binary-only hash-verified Linux x86_64 wheel
downloads succeed for 3.12/3.13/3.14; these are availability checks, not execution evidence.
Scoped lint/format **four files**, import isolation **zero violations**, narrow mypy
**46 files**, frontend **47**, both YAML parses and `git diff --check` pass.

Preserve **269 of 270 application/frontend payloads**, all frontend bytes, **68 artifacts**,
**five ignored raw recordings**, previous qualification records and **577 of 591** tracked
starting files. The one deliberate application edit is the atomic-JSON helper.
Enumerate the 14 intentional existing-file edits and exact hashes/commands in
`qualification/2026-12-12-dependency-locks/`. Project venv and financial/authority defaults
are untouched. Hosted CI, local 3.13 execution, other platforms, global lint/format, broader
typing, bootstrap trust, bit-identical builds and vulnerability/secret scanning are not
qualified here. No provider-authentication/private-key access, actual provisioning,
actual paper session, promotion, economic evidence or agent commit/push.

**Delivery.** The old temporary ZIP is unavailable; reconstruct its 137 source/report paths
from baseline-to-HEAD Git, preserving historical records and the three documented legacy
deletions. Verify the new cumulative root-relative delta against `4d3caf7` at
`build/netos-remediation-4d3caf7-dependency-locks-20261212.zip`, including CRC, exact current
bytes/membership, manifest and adjacent SHA-256. Do not claim the prior unavailable ZIP's
CRC was rechecked. Exclude credentials, raw recordings, local artifacts, environments,
caches, build outputs and reviews from the source delta.

**Remaining and next.** This closes the scoped Python/dependency mechanical increment,
not the audit or paper activation. The 12 December read-only readiness check still exits
2 (blocked): five known recordings and 33 unknown operator inputs; no execution.
Actual source permission, book-clock and finalized
publication/revision evidence plus an approved operator component/key/retained-head bundle
remain missing. The smallest useful experiment is a permitted prospective regular-session
capture with pinned instrument/session evidence, followed by actual approved bound preflight
and operator rehearsal. Stop on unknown source/time/authority, accounting mismatch,
insufficient headroom, unconfirmed/late cancellation or missed flatness; preserve positions
and evidence. See [setup](../requirements/README.md) and the
[first-session packet](paper-first-session-rehearsal.md).

## 11 December 2026 — Feed discovery and operator rehearsal (ADR-66)

Continue ADR-65 on HEAD `86cb7f45e220f33bc95fa76a407066fc83aebf0d`. Checkpoint
582 starting source/report/config files and 68 local artifacts; preserve existing dirty
work, all previous qualification records, UI and financial/authority defaults. The owner
requests the feed/operator rehearsal and does not know the evidence/configuration paths;
locate known project recordings and prepare the concrete missing-input report locally.

**Observed.** The four ignored `data/live/captures` files are present: three contain no
frames, while the fourth has two frames and one UNKNOWN-session quote with no book time.
A separate legacy probe recording resets its sequence and is refused diagnostically. The
proposed Application Support operator root is absent. The existing worksheet still has no
approved instrument/tick/risk/sizing/operating bundle, public verification key or retained
heads. Preserve the confirmed Mac/internal-broker/INR 10,000 choices; proposed numeric limits
are not operator approval. No provider credential/authentication or actual grant operation.

**Implemented.** Add a bounded read-only capture/setup diagnostic with immutable no-execution
status and an explicit operator decision packet. Exercise the full captured ORB policy with
signed TEST-ONLY account/control roots, independent monitor, operating limits, actual cap/
trigger exits, STOP and fresh-process read-only account inspection. Synthetic engineering
rehearsal must remain separate from actual source/operator qualification. Record actual
blockers rather than fabricate bars, book clocks, permissions, approvals or receipts.


**Evidence.** Thirteen new diagnostic/rehearsal cases pass / 19.16 seconds. The focused
selection including the existing preflight cases passes 51 / 37.30 seconds. Initial new
failures are fixture-only: omitted stress sensitivity and an incorrect STOP-branch action
count; correct them without runtime changes. The retained rehearsal records entry ceilings
31 then 24, action counts 42/42/39, target-flat versus residual 6/8 shares, confirmed within-
budget cancellation and fresh-process account reconstruction without writes/reopening.
Actual readiness exits **2 (blocked)** as designed: five known recordings, no qualified
feed, 33 unknown operator fields after honoring confirmed capital, and absent candidate
roots. The legacy probe resets sequences and is refused rather than relabelled. Eighteen
old observer snapshots have no finalization fields; they do not supply the required bars.

Final configured suite: **2,577 passed, 5 artifact-lane skips, 115 subtests passed /
534.06 seconds**. Frontend **47**, import isolation **zero violations**, narrow mypy
**46 files**, scoped Ruff lint/format **four files** and `git diff --check` pass. All 270
application/frontend payload files match the preceding qualified distribution; package
build/install checks are not rerun or claimed for this checkout-only tooling/test change.
Preserve all 68 artifacts, five ignored raw recordings, all frontend files, prior
qualification records and 573 of 582 starting files; nine intentional existing-file edits
are enumerated. No runtime policy, financial/authority defaults, actual controls/accounts,
actual credential/private-key access, authenticated provider request, commit/push or dependency
installation. Commands, hashes and limits:
`qualification/2026-12-11-feed-operator-rehearsal/`. See [packet](paper-first-session-rehearsal.md).

**Remaining and next.** Actual-feed/operator qualification is not closed. Resolve permitted
regular-market source book-clock and candle finalization/publication/revision evidence,
then qualify prospective bars/books with pinned instrument/session metadata. Review actual
risk/sizing/fee/session/operating inputs, provision operator-owned controls/account/public
key and independent heads outside runtime, then run actual bound preflight and rehearsal.
A provider clarification request is drafted, not sent. No credentials, actual grant/root,
financial default, old capture/report, UI, real/actual paper session, promotion or economic
result is changed or gained. Stop on unknown source/time/session/authority, budget/headroom
refusal, uncertain accounting/duplicate effects, late or unconfirmed cancellation or missed
flatness. Preserve positions/evidence; never invent an exit or reopen a used root.

**Delivery.** Verified cumulative root-relative source/report delta against `4d3caf7`:
`/tmp/netos-remediation-4d3caf7-feed-operator-rehearsal-20261211.zip`. Retain all 128 prior
payload paths and the existing three deletions. Verify CRC, exact membership/current
bytes and hashes, manifest and adjacent SHA-256. Exclude raw recordings, credentials,
local artifacts, caches, environments, builds and reviews.

## 11 December 2026 — Governed ORB-15 caps and bracket execution (ADR-65)

Resume on HEAD `1b00b9caeb2f26a8c684094d8e2070d5099f9192`, preserving preceding dirty
work. Checkpoint 575 source/report/config files (reviews excluded) and 68 local artifacts.
No financial/fee/authority defaults, prior qualification records, provider/account/credential
actions, actual operator activation, project dependency installs or agent commits/pushes.

**Implemented.** The explicit full captured policy binds a new execution contract; default
signal-only mode remains. Derive generic reduce-only per-book terms from actual cumulative
entry fees/turnover, worst adverse ask, frozen stop, reserve/exposure/loss budgets and all
prior ceilings. Enforce adverse tick rounding and actual-fill checks before booking. Reject
zero-feasible entry or cancel its unfilled remainder at the cap; keep actual shares/fees.
Rebuild weighted-entry brackets from captured PROCESS/fill prefixes and latch the first
eligible ordered stop/target bid. Cancel entries before ordinary risk/sizer-derived exits;
new exits require later eligible books. Retain STOP, rate/time/data/operating vetoes,
no re-entry and truthful daily flat/nonflat observations. Fresh read-only reconstruction
rederives caps and trigger/candidate history; it never reopens execution.

**Evidence.** Initial collection fails on the absent helper module. Early implementation
regressions expose unsampled dispatcher-clock access and a private journal attribute mismatch;
fix both. The first focused run passes 68 cases. Expanded fresh-process recovery reproduces
raw-Decimal hashing in the cap verifier; compare canonical journal encodings. Fixture-only
corrections use existing cost fields, owner-safe reads, removed zero holdings, existing
exception types and feasible setup. The first full run passes 2,562 cases + 115 subtests;
final review then reproduces two failing foreign source/venue tests in the new cap helper.
Require pinned book instrument/source/venue and ignore foreign trigger books. Repeat final
verification and rebuild/install from these final sources.

All **28 new cases pass / 94.66 seconds**. Final configured suite: **2,564 passed,
5 artifact-lane skips and 115 subtests passed / 525.56 seconds**. All five installed
artifact cases pass on each fresh Python 3.12.13 and 3.14.6 environment; both pip checks pass.
Frontend **47**, import isolation **zero violations**, mypy domain/shared **46 files**,
scoped lint **16 files**, broker lint with inherited E501 excluded and format **17 files**
pass; `git diff --check` passes. Broker formatting leaves 20 inherited E501 lines (33 before),
without new long-line content; global lint is not claimed passing. Preserve all 68 artifacts,
all frontend files, all previous qualification records and 552 of 575 starting files.
Enumerate the 23 intentional existing-file edits and exact commands/hashes in
`qualification/2026-12-11-governed-orb-execution/`. Hosted CI, a full 3.12 application suite,
global lint/format and broader typing are not claimed executed.

**Remaining and next.** This closes the bounded governed entry/exit engineering increment,
not all Phase 3 or actual paper activation. Scenario budgets cannot cap realized gap loss.
Next qualify permitted actual finalized bars/books/session clocks and instrument/tick
metadata, pin approved risk/sizing/fee/operating inputs and perform an operator-owned
intended-host rehearsal with independent retained receipts. Proposed plan numbers are not
approved settings. Economic, AI/MCP, mechanical and paid-service gates remain separate.
Stop on ambiguous/missing/late source, unknown authority/time, risk/budget/headroom refusal,
uncertain accounting or missed flatness. Retain actual positions/evidence; never invent an
exit or reopen a used root. See [execution contract](governed-orb15-execution.md).

**Delivery.** Verified cumulative source/report delta against `4d3caf7`:
`/tmp/netos-remediation-4d3caf7-governed-orb-execution-20261211.zip`. Retain all 118 prior
payload paths and the three existing standalone-page deletions, with manifest and adjacent
SHA-256. Exclude credentials, raw captures, local artifacts, environments, caches, builds
and reviews. Dated final evidence: `qualification/2026-12-11-governed-orb-execution/`.

## 10 December 2026 — Captured ORB-15 signal binding (ADR-64)

Continue from ADR-63 on HEAD `1b00b9caeb2f26a8c684094d8e2070d5099f9192`.
Checkpoint 568 starting source/report/config files (excluding review material) and 68 local
artifacts. Preserve prior dirty work, original frontend, financial/fee/authority defaults,
old reports and journals. No provider/account/credential operation, real grant provisioning,
commit/push or project dependency installation.

**Implemented.** Introduce an explicit finalized as-traded one-minute BAR_START subtype of
canonical `LiveObservation`. Require finalization/publication/arrival metadata and a capture
reference; extend the existing allowlisted journal decoder. Ordinary quotes/observations
never become bars. The opt-in `CapturedOrb15Policy` rebuilds a bounded accepted ASSESS prefix
from the existing feed journal, using the latest of publication, receipt, ingestion and local
processing time for availability. Pin one instrument/source/venue/India regular session,
explicit session open, plan and signal-delay limit. Reuse the original `screen_session` and
its frozen close-plus-lag minute selection; missing/late minutes fail, late revisions cannot
repair or rewrite an earlier selection. Expired signals remain recorded but emit no BUY.

`CapturedOrb15Strategy` receives only immutable features, emits a deterministic allocation
hint and has no ledger, broker or authority handle. Bind the concrete adapter/policy to the
signed intraday schedule, capital and actual cost schedule content. Check expected candidates
again before ordinary risk/sizing; any previously submitted BUY suppresses another entry,
including after cancellation or exit. Retain operator quantity/allocation vetoes, STOP,
later-book partial fills, daily liquidation and read-only candidate/feature reconstruction.
Caller snapshots remain forbidden. No hypothesis quantity is used as an executable quantity.

**Evidence.** Initial collection fails because the module is absent, not 37 independent
production defects. A focused negative test reproduces a new binding gap: a custom fee
schedule using the same name passes while signal feasibility uses standard rates. Pin
actual schedule contents and concrete cost implementation; the regression then passes.
Fixture-only corrections explicitly declare REGULAR metadata, the actual cost version,
the existing candidate field/exception type and the imported synthetic key fixture.
All **37 new cases pass / 16.39 seconds**, including frozen/early revisions, future/late/
ambiguous input refusal, signal expiry, candidate substitution, lower-risk veto, STOP,
partial fills, daily flatness, fresh Python reconstruction without writes, and semantic
rejection of a false feature claim after rechaining from a retained genesis minimum.
Full configured suite passes **2,536 tests + 115 subtests**, with five separately
selected artifact tests skipped, in **405.53 seconds**. All five artifact cases pass
on fresh installed Python 3.12.13 and 3.14.6 environments; both `pip check`s pass. Frontend
**47**, import isolation **zero violations**, mypy domain/shared **46 files** and scoped
Ruff lint/format **eight files** pass; `git diff --check` passes. Preserve all 68 artifacts,
all frontend files, all prior qualification records and 554 of 568 starting files. The 14
intentional existing-file changes are enumerated. Exact commands, hashes and unperformed
gates: `qualification/2026-12-10-governed-orb15/`. Hosted CI, a full 3.12 application suite
and global lint/format/broader typing are not claimed executed.

**Remaining and next.** This closes the bounded governed captured-feature/candidate signal
binding, not the full ORB-15 execution contract or Phase 3. Before actual paper activation,
compose and verify fee-inclusive entry exposure/reserve/stop-scenario ceilings at actual
partial-fill prices, range-low stops and weighted-entry targets, ordered later-book exit
triggers and incomplete-exit recovery in this governed broker. The offline adapter's
brackets/caps do not apply automatically. Next smallest engineering experiment: one
manufactured governed entry with an adverse partial fill, bounded scenario sizing and a
stop trigger that fills only on a later book; retain STOP and every risk veto. Separately
qualify permitted actual bars/books/session clocks, instrument/tick metadata and approved
risk/sizing/fee/operating inputs, then operator-owned provisioning/retention and intended-host
rehearsal. Proposed plan numbers are not approval. No actual paper session, strategy
promotion, economic result or AI/MCP connection is gained. Stop on ambiguous/missing/late
bars, stale signal, authority/risk/budget refusal, uncertain accounting or missed flatness;
retain actual positions and evidence, never invent an exit or reopen a used root.

**Delivery.** Verified cumulative source/report delta against `4d3caf7`:
`/tmp/netos-remediation-4d3caf7-governed-orb15-20261210.zip`. Retain all 110 previous
payload paths, required three standalone-page deletions, manifest and adjacent SHA-256;
exclude credentials, raw captures, local artifacts, caches, environments, built distributions
and reviews. See [signal binding contract](governed-orb15-signal.md).

## 10 December 2026 — Governed intraday closeout (ADR-63)

Starting HEAD: `1b00b9caeb2f26a8c684094d8e2070d5099f9192`, with prior composition,
evaluation and distribution work still dirty. Prioritize Phase 3's intraday paper path.
Preserve prior sources/frontend/artifacts and all financial/fee/authority defaults. No
provider/account/credential action, real grant provisioning, commit/push or project dependency
installation. Actual permitted source/book evidence and approved operator settings remain pending.

**Implemented.** Add an explicit one-India-date schedule to signed dispatcher configuration:
opening, entry cutoff, liquidation start and flat deadline. Require INTRADAY costs, captured
features and the actual sampled dispatch clock. Suppress new BUYs outside the entry window;
cancel pending entry remainders independently of feed traffic. Per-request physical-time
checks run around durable submission intents and before fill booking, with request-bound
receipts. No cached logical sample permits a later BUY or post-deadline fill.

Derive zero-allocation liquidation candidates only for held shares not covered by pending
SELLs. Run the existing risk engine, signed quantity cap and sizer; count automatic decisions
against operating bounds. Retain STOP, rate/risk vetoes, current data checks, partial fills,
cumulative INTRADAY fees and actual later-book liquidity. Avoid repeated idle attempts without
changed source/broker state. The feed driver still must supply/execute eligible later books.

At the independent flat deadline, fence admission, cancel known pending orders and record
one actual portfolio/lifecycle observation. Report residual shares truthfully; cancellation
is not a closing fill. Missing or incomplete evidence establishes no flat completion.
Extend only the account receipt vocabulary for the two safety actions. Read-only risk/account
reconstruction replays policy candidates and physical order checks, verifies entry-only
cancellations and rejects missing/false flat observations. Used-session reopening stays false.

**Evidence.** Initial collection fails on the missing module, not 27 independent
production defects. Boundary regressions reproduce unprotected direct fresh-session clock
adoption; strict supervision reproduces the account action vocabulary omission. Fix both.
Fixture corrections are separate: use explicit synthetic clock bounds that allow test jumps,
retain the pytest fixture alias, initialize the optional intraday field in the constructor-free
heartbeat fixture, and use a genesis risk minimum when testing semantic rejection
of a rechained false claim (the stronger retained original head already refuses the rewrite).
The final new module passes **27 cases / 13.64 seconds**, including strict supervised operating
bounds, flat/nonflat exits, adverse price, slow-cost cutoff/deadline refusal, STOP/risk veto,
no-op conservation, fresh account inspection and a separate Python read-only reconstruction.
The earlier focused run passes **271 cases / 93.47 seconds** before final strict additions.
The first full run reports **2,498 passed, one failed, five artifact-lane skips and 115 subtests**;
the failure is the constructor-free heartbeat fixture missing `_intraday`. Initialize it to
`None`; the regression passes without changing production heartbeat behavior.
Final full configured suite: **2,499 passed, 5 artifact-lane skips and 115 subtests
passed / 378.16 seconds**. Frontend **47**, import isolation **zero violations**, mypy
domain/shared **46 files** and scoped Ruff lint/format **13 files** pass. Rebuilt sdist-to-wheel
installation: **five artifact checks pass on each of Python 3.12.13 and 3.14.6**; both `pip check`s
pass. Preserve all original frontend files, all 68 artifacts and 549 of 567 starting files;
the 18 deliberate existing-file edits are enumerated separately. Exact commands, hashes and
limitations: `qualification/2026-12-10-governed-intraday/`. Hosted CI, a full 3.12 application
suite, global lint/format and actual operating qualification are not gained.

**Remaining and fastest path to paper.** This closes bounded governed daily-closeout
implementation, not full Phase 3. Next local engineering: compose ORB-15 captured finalized
bars/features and its candidate/stop contract with this governed path; the offline research
adapter alone is not that binding. Before actual paper activation, qualify permitted feed/
book/session/finalization evidence, pin the instrument/tick and approved risk/sizing/fee/
operating inputs, provision operator-owned controls/roots and independent retained receipts,
and rehearse partial fill/STOP/daily flatness/fresh-process inspection on this Mac. Existing
proposed numbers are not approved settings. Actual operating, economic/holdout, AI/MCP,
mechanical and paid-service gates remain open. No actual paper session or promotion is claimed.
Stop on unknown authority/time/source/session, invalid data, risk/budget/headroom refusal,
incomplete accounting or a missed flat deadline. Preserve positions/evidence; never invent
an exit or reopen a used root. See [contract](governed-intraday-closeout.md).

**Delivery.** Cumulative root-relative delta against `4d3caf7`:
`/tmp/netos-remediation-4d3caf7-governed-intraday-20261210.zip`, with manifest, adjacent
SHA-256 and the three existing standalone-page deletions in DELETIONS.txt. Retain previous
payload paths at current bytes; verify CRC/membership/current hashes. Exclude credentials,
raw market data, local artifacts, caches, virtualenvs, built distributions and reviews.

## 10 December 2026 — Installed distribution and frontend assets (ADR-62 / F11)

Starting HEAD: `1b00b9caeb2f26a8c684094d8e2070d5099f9192`, preserving all preceding
dirty composition/evaluation work. Permitted intraday history and recorded book-time evidence
remain pending per the latest owner record. Resume the unblocked mechanical track; no
provider/account/credential action, git commit/push or financial/authority policy change.

**Implemented.** Replace the stale package inventory with regular-subpackage discovery
inside explicit application families. Ship the existing eight frontend assets through a
new package marker; retain all original frontend source bytes and the console's static path.
Bound sdist contents and disable implicit wheel package data. Checkout development tools
remain checkout-only. Add five artifact regressions and a separate 3.12/3.14 distribution
CI lane; ordinary tests explicitly skip this lane without built-artifact inputs.

**Evidence.** All five regressions fail before the fix. The original wheel omits 80 existing
application Python files and all eight frontend assets. New wheels contain 257 Python files
(including the new frontend marker) and eight assets. Build from the sdist and install into
fresh venvs. Isolated subprocesses outside the checkout import 256 modules, exercise the
console entry point and real HTTP assets/health, and verify read-only/loopback/path/Host
restrictions. Exact final commands, versions, full-suite results and preservation hashes:
`qualification/2026-12-10-distribution/`. Synthetic exclusion sentinels are used in disposable
source copies; no actual credential/raw-capture bytes are ingested or shipped.

**Final verification.** Full configured suite: **2,472 passed, 5 artifact-lane skips and
115 subtests passed / 416.74 seconds**. The five artifact cases independently pass on each
installed interpreter: **3.14.6, 0.98 seconds; 3.12.13, 0.96 seconds**. Both `pip check`s pass.
Frontend: **47 passed**; import isolation: **zero violations**; mypy domain/shared: **46 files**.
New Python files pass scoped Ruff lint/format; `git diff --check` passes. Full application
suite on 3.12, other declared Python versions and hosted CI are not claimed verified.

Build tools and existing declared runtime requirements are installed only in disposable
build/install environments. Project `.venv`, runtime bounds, Python support declarations,
line length, risk and fee schedules remain unchanged. Hosted CI is not claimed executed.

**Remaining and next.** F11 package/assets and clean-wheel acceptance are closed locally;
the mechanical track and audit are not complete. Python version/support policy, dependency
locking, global lint/format, broader typing/CI, checker consolidation and secret scanning
remain open. Independently qualify pending permitted canonical history/book evidence before
an exploratory three-arm comparison. Actual-feed/governed-paper composition, operator
limits/provisioning/retention/recovery, economic and paid-service gates remain open. No
actual paper session, strategy promotion, profitability or AI/MCP connection is gained.
Stop distribution qualification on missing/different files, unexpected material or failed
isolated execution. See [distribution contract](distribution.md).

**Delivery.** Cumulative root-relative delta against `4d3caf7`, retaining preceding source/
report members at current bytes and the three existing standalone-page deletions:
`/tmp/netos-remediation-4d3caf7-distribution-20261210.zip`, with manifest and adjacent SHA-256.
Verify CRC, membership/current bytes and per-file hashes; exclude wheels, sdists, credentials,
raw market records, local artifacts, caches and reviews.

## 10 December 2026 — Three-arm offline comparison facility (ADR-61)

Starting HEAD: `1b00b9caeb2f26a8c684094d8e2070d5099f9192`, with the preceding composition
batch still dirty/untracked. Preserve that work and the 547-file starting snapshot. No
agent commit/push, provider/account API, credentials, dependency or financial/authority
default operation. The owner confirms permitted intraday history and recorded quote/book-time
evidence are **still pending**. No request for those credentials or repeated status approval.

**Implemented.** Run ORB-15, no-trade cash and a separately identified first-post-range-close
baseline through the same existing public research/pipeline harness. Preserve range-low
brackets, actual-entry targets, caps, costs, risk/sizing and journal refusal. Bind common
inputs/configuration and detect changes between arms. Structural preflight reuses the
existing validators, checks subsequent entry/square-off books and never grants rights or
independent clock qualification. Index book arrivals without changing admission/capacity.
Retain failures/positions; only score completed flat sessions net of booked fees. Failed
arms have null net results and suppress comparisons. Gap losses are never capped to the
scenario budget. The strict general-purpose comparator remains unchanged.

An explicit canonical-JSON CLI writes the three existing run artifacts and a hashed paired
report into a new private directory. No synthetic-demo switch, provider fetch, broker
activation or implicit session policy. Refuse overwrites and record malformed-input failure.
Source labels and successful structural checks remain unqualified input declarations.

**Evidence.** Fourteen initial cases fail because the module is absent, not because of
14 independent defects. CLI regressions expose empty-ledger error reporting and boolean
bar/depth price conversion; correct these and a separate test-reader import. Final new
module: **29 passed / 2.45 seconds**. Pipeline tests retain lower-risk veto and missing-journal
refusal. New cases also cover source revisions, late signal coverage, invalid/missing books,
changed inputs, deterministic reports, negative gap results and no-overwrite persistence.
Full configured suite: **2,472 passed + 115 subtests / 371.26 seconds**. Frontend
**43 + 4 = 47 passed**, import isolation **zero violations**, mypy domain/shared **46 files pass**.
Scoped Ruff lint/format pass. Default screen reports match HEAD for breakout, no-breakout
and late-source inputs. Global lint/format, clean-wheel and Python 3.12 remain open.

**Preservation and delivery.** Original frontend entry HTML/stylesheet match `749edd5`;
all starting frontend sources are preserved. The local artifact checkpoint has 68 files
(the earlier 66 plus two observation files), with no regeneration. The old independent
66-file manifest and preceding cumulative ZIP are absent from their recorded `/tmp` paths;
do not claim a new comparison against either unavailable file. Reconstruct the cumulative
root-relative delta against `4d3caf7`, retaining prior current source/report paths and the
three standalone-page deletions. New archive:
`/tmp/netos-remediation-4d3caf7-orb15-evaluation-20261210.zip`, with manifest and adjacent
SHA-256; verify CRC/membership/current hashes. No raw market data, local artifacts,
credentials, caches or reviews. Source hashes/preservation and commands:
`qualification/2026-12-10-orb15-evaluation/`.

**Remaining and next.** Comparison tooling is ready; actual data and economic qualification
are not. Obtain and qualify permitted canonical bars and executable-book evidence, pin one
instrument/session and policies, and retain the three-arm exploratory result including
failed trials/vetoes and prior data exposure. Independent commitment, untouched samples and
economic uncertainty analysis remain necessary for confirmatory claims. No actual paper
session, promoted strategy, profit evidence or AI/MCP connection. Actual-feed/governed
internal-paper composition, approved numeric policies, host/retention/recovery and operating
qualification remain open. Audit and Phase 3 remain **PARTIALLY COMPLETE**. Stop on unknown
rights/timing/session evidence, invalid/missing source/books, changed inputs, risk/budget/
journal failure or an unfilled exit. See [evaluation contract](orb15-evaluation.md).

## 6 December 2026 — ORB-15 research composition (ADR-60)

Starting/verification clean HEAD: `1b00b9caeb2f26a8c684094d8e2070d5099f9192`. Previous work was committed externally
before this turn; no agent git commit/push. Snapshot 547 tracked files. Preserve unrelated
sources, all frontend files, 66 original artifacts, fee/risk/authority defaults and earlier
qualification records. No provider/account API, credentials or dependency operation.

**Implemented.** Compose the existing ORB-15 screen through both public offline harnesses.
An explicit pinned source/instrument/ScreenPlan emits only a CandidateTrade. Replay adds
minute close-plus-lag clocks and independently validates the consumed prefix. Late/missing
required bars fail; later revisions cannot rewrite the frozen range/signal. Pin stop to
range low and recompute conservative tick-rounded targets from actual weighted entry fills.
Reprice entry scenario loss, reserve and exposure with shared cumulative INTRADAY costs.
A total entry share ceiling can only shrink; unused remainder is refused before another
fill once that ceiling is reached. Pipeline risk/sizing vetoes and daily flat deadline
remain enforced. Generic delivery/intraday identities, including the pipeline dataclass
configuration marker, remain compatible. ORB receives a distinct version label.

**Evidence.** The 18 initial tests fail because the composition module is absent; do not
count them as separate defects. Expanded regressions catch cheaper-book entry growth,
source-prefix substitution and late/revised source effects. Fixture corrections preserve
UNKNOWN-availability validation and the lower-policy risk rejection. Actual stop-gap losses
can exceed the modelled budget and are reported without capping or inventing a stop fill.
Final focused suites: **276 passed / 11.18 seconds**. ORB cases: **51**.
Full configured suite: **2,443 passed + 115 subtests / 439.27 seconds**.
Frontend **47 passed**, import isolation **zero violations**, mypy domain/shared **46 files**.
Scoped new/modified module/test Ruff lint/format pass; legacy lint remains, with zero
findings on added source lines. Global lint/format, clean-wheel and Python 3.12 remain open.
Exact commands/counts, source hashes and preservation: `qualification/2026-12-06-orb15-composition/`.

**Remaining and next.** This is an executable research candidate, not a promoted strategy,
qualified actual data, paper session, AI/MCP connection or economic result. Audit and
Phase 3 remain **PARTIALLY COMPLETE**. Next qualify permitted canonical source/history,
book/finalization/calendar metadata and evaluate the frozen strategy against declared cash
and simple same-session baselines with identical costs and execution assumptions. Record
negative trials, failed days and prior data exposure; use independent commitment before
confirmatory claims. Actual-feed/internal-paper composition, approved numeric operator
policies, provisioning/retention, recovery and operating qualification remain open. Stop on
unknown evidence, prefix disagreement, risk/budget failure or an unfilled exit. See
`orb15-composition.md`; synthetic/proposed values approve no actual trading policy.

**Delivery.** Cumulative root-relative delta against `4d3caf7`:
`/tmp/netos-remediation-4d3caf7-orb15-composition-20261206.zip`. Retain all preceding
81 source/report members at current bytes plus manifest, adjacent SHA-256 and three
existing standalone-page deletions. Verify CRC, exact membership, current bytes and per-file
hashes; exclude credentials, raw market records, original local artifacts, caches and reviews.


## 6 December 2026 — Offline intraday execution and flat deadline (ADR-59)

Starting/verification HEAD: `b310e8e907169320b2d552d60a0e51d01bdb8586`. Resume the
recorded next step in the existing project; preserve the 25 starting dirty/untracked
files except deliberate status/observer wording updates, the original frontend and all
66 original artifacts. No agent git commit/push, API/account/credential operation,
dependency, fee schedule or approved financial/authority change.

**Implemented.** Both `ResearchHarness` and `PipelineHarness` accept an explicit opt-in
intraday policy, availability ledger and separate canonical execution quotes. Require
known completed-bar availability, one instrument/India-local session and declared clocks,
tick, book-age/basis, participation, slippage and bracket settings. Fill only on a strictly
later eligible book; replayed packets do not create liquidity. Reprice/reduce quantities
at execution with fee-inclusive cash. Pipeline fills recheck existing risk/sizing, current
universe and other reservations; forced exits bypass no veto. Use shared cumulative
per-order INTRADAY charges and attributable partial-fill evidence.

Ordered observed bids trigger percentage stop/target decisions; adverse gaps fill at the
later book, not the trigger. Cancel/refuse entry remainders at cutoff or bracket trigger.
Daily square-off must actually finish before the flat deadline or the run fails with
remaining positions. No invented closing fill. Marks age from book time, not receipt.
If fees make the last share unaffordable, refuse it without zero-quantity fee accrual or
cash/liquidity mutation. Keep default delivery behavior and identities compatible and
INTRADAY refused without the explicit contract. New intraday version labels distinguish
this model. Actual-feed UNKNOWN denial remains; observer wording now names the still-open
actual-feed composition. Historical journals and original frontend are unchanged.

**Evidence.** Initial public-path module: **10 failed, one passed** before implementation.
Two compatibility failures expose the optional-field identity and broker-call regressions;
restore the original delivery contract. Additional failing regressions catch book-age
mark expiry and last-share fee-budget handling. Record fixture corrections separately.
Final focused suites: **186 passed / 7.23 seconds**;
new intraday module: **65 cases**. Full configured suite:
**2,392 passed + 115 subtests / 339.67 seconds**.
One superseded full attempt is interrupted and not claimed as passed. Frontend **47**,
import isolation **zero violations**, mypy domain/shared **46 files**. New module/test and
observer pass scoped Ruff lint/format. Existing modified sources retain lint debt; zero
findings on added source lines. Global lint/format, clean-wheel and Python 3.12 remain open.
Hashes and preservation: `qualification/2026-12-06-intraday-execution/verification.json`.

**Remaining and next.** This closes only bounded offline execution-model implementation.
The audit/Phase 3 remain **PARTIALLY COMPLETE**. No actual operator session, paper trade,
AI/MCP connection or profitability claim. The percentage bracket does not implement the
ORB-15 range-low stop or compose its advisory signal as an active strategy. Next compose
that exact signal/stop policy through the existing interface and evaluate qualified,
permitted inputs against declared cash and simple-session baselines. Actual-feed/governed
internal-broker composition, provider rights/time/calendar/session/finalization evidence,
operator limits/provisioning/retention and operating qualification remain open. Stop on
unknown evidence, stale held marks, risk/budget failure or an unfilled exit.
See `intraday-execution.md`; synthetic policy numbers approve no actual session.

**Delivery.** Cumulative root-relative delta against `4d3caf7`:
`/tmp/netos-remediation-4d3caf7-intraday-execution-20261206.zip`. Retain all preceding
70 source/report members at current bytes, manifest, adjacent SHA-256 and three existing
standalone-page deletions. Verify CRC, exact membership, current bytes and per-file hashes.
Exclude secrets, raw market records, original local artifacts, caches and reviews.


## 5 December 2026 — Session-extension decoding and current audit status (ADR-58)

Starting HEAD: `b310e8e907169320b2d552d60a0e51d01bdb8586`, with the original-frontend
restoration and ADR-57 changes retained. Snapshot the 18 existing dirty/untracked files
before this batch. Preserve unrelated starting sources, original frontend entry/style,
the prior qualification record and all 66 original stored artifacts. No agent git commit,
push, dependency change, risk/fee/authority change, market/account API or credential operation.

**Owner request and audit answer.** Resume the next paper-harness work and state whether
`audit-reconciliation-and-plan.md` is complete. **It is not complete.** Add a dated phase
matrix to that original document. Evidence-integrity and execution components have fixes;
independent source/time trust, complete governed operations, data/rights qualification,
intraday execution, mechanical work, strategy evidence and paid-service gates remain open.
The AI/MCP research connection is also unimplemented. Preserve the original November plan.

**Implemented through the existing feed path.** Re-check official public Upstox docs/proto
and decode StatusInfo, separate CAS/pre-open maps, wrapped indicative price, signed auction
quantities and provider eligibility. Strictly validate known wire types. Preserve unknown
nested/map-entry bytes. Reject duplicate singular fields/map keys/key-value fields so later
bytes cannot erase an auction marker. Session events retain the neutral scope, raw label,
provider transition timestamp, receipt time and capture reference separately. Missing or
invalid provider time stays unknown; absent proto3 eligibility is not asserted false.

Mapper configuration v3 preserves the lifetime UNKNOWN fence for recognized or unknown
session extensions and indicative-only updates. Malformed frames immediately invalidate
cached readiness. The existing FeedPipeline forwards transport changes; reconnect requires
a new segment status and never clears a lifetime denial fence. No default threshold,
automatic qualification/reset, calendar or executable liquidity is inferred. Old journals
are not rewritten/relabelled for the new mapping contract.

**Evidence.** Initial 31-test regression module: **28 failed, 3 passed** before the fix.
Three further tests reproduce duplicate-field erasure. Correct a test fixture whose second
LTPC was rejected by the new strict rule; production rejection is retained. Interrupted full
test attempts are not claimed as passes. Final focused feed/mapper/readiness/recovery/startup
checks: **198 passed + 4 subtests / 16.05 seconds**. Final full checks/source hashes are in
`qualification/2026-12-05-session-extensions/verification.json`.
The completed full configured suite passes **2,327 tests + 115 subtests / 371.93 seconds**.

The unchanged private 4 December capture remaps through FeedPipeline: **11 frames,
10 quotes, zero rejections, zero unknown fields** (previously 74). Four CAS_LM_START
events retain their separate transition times. **All ten quotes remain UNKNOWN**; no
order is emitted. Capture SHA-256 and counts only are shipped, not raw market records.
This qualifies the exercised decoding boundary, not regular-market execution or a strategy.

Import isolation passes with zero violations; mypy domain/shared passes 46 files; existing
frontend suites pass 47 cases. Three scoped test/pipeline files pass Ruff lint/format;
mapper/contract retain 44 existing E501 findings, with zero findings on added lines.
Global lint/format, clean-wheel, Python 3.12 and operating qualification are not gained.
Python remains 3.14.6. Original UI and existing stored history are unchanged in this batch.

**Next and stop criteria.** Implement the opt-in intraday contract through the existing
public harness: known availability before entry, subsequent-price repricing/resizing,
adverse gaps/ambiguous exits, partial fills, joint fee-inclusive budgets and daily square-off.
Retain the default INTRADAY refusal until those tests pass. Independently qualify CAS/pre-open
eligibility, transition and calendar/source/book-time semantics before releasing the deny-only
mapper policy. Stop on unknown session, authority, availability, liquidity, budget or exit
state. No actual operator session, paper trade, AI orchestration or profitability is claimed.
See `upstox-session-extensions.md`; Phase 3 and the full audit remain **PARTIALLY COMPLETE**.

**Delivery.** Cumulative root-relative delta against `4d3caf7`:
`/tmp/netos-remediation-4d3caf7-session-extensions-20261205.zip`. Retain the preceding
63 source/report members at current bytes; include a manifest, adjacent SHA-256 and the
three existing standalone-page deletions in DELETIONS.txt. Verify CRC, exact membership,
current file bytes and per-file hashes. Exclude credentials, original local artifacts,
raw market records, caches, reviews and prior archives.

## 4 December 2026 — Actual provider data in the original NetOS frontend (ADR-57)

The owner requests checking configured providers, actual market data, the existing frontend
and eventual AI/MCP research access. Starting HEAD `749edd5` advances externally to
`b310e8e` during this work; no agent git commit/push occurs. The original frontend exists;
its controller was reading recorded runs, not live observations or an AI trading loop.

**Actual checks.** At 15:20 IST, existing Upstox credentials successfully retrieve market
status/full quote (HTTP 200). NSE segment NORMAL_OPEN coexists with CAS_LM_START for eligible
securities. A private V3 capture at 15:20:49–15:21:44 yields **11 frames, 10 quotes, zero
mapping rejections, 74 unknown fields and zero LTP changes**. Groww key/secret configuration
is present, but the existing token-authentication request returns **HTTP 403**, with no
usable token retained. Breeze configuration is absent and is not queried. No additional
working paper service is established. No real order or account operation occurs.

**Frontend correction.** A separate live HTML page was initially added/opened. The owner
correctly rejects that choice. Delete its three files and reuse the original NetOS entry,
application controller, navigation, command-centre panels, seven role tiles and eight-stage
workflow visualization. Entry HTML and stylesheet remain identical to pre-change 749edd5.
Reconnect the backend to the existing `.demo-artifacts` root; all **66** original files,
four full run/four journal directories and five run-list entries are preserved. Recorded
views retain synthetic/replay labels. Actual observations use their own provenance and
never fabricate orders, equity, P&L or AI activity. A missing `kv` import caused the first
integration render to fail; corrected and covered by a controller-level regression.

Use a bounded, read-only tools-layer collector and a fixed local snapshot GET endpoint.
Tokens stay outside the console; the endpoint forces execution authorization false.
Refresh the original Command Centre, preserve selected stages, escape provider fields,
flag stale/stopped/error observations and distinguish closed/auction market state.
The current finite observation has finished. The provider now reports NORMAL_CLOSE.

**Reproduced execution defect.** Real MarketInfo field 2 carries CAS status beside the
old segment status. The old mapper preserves it as unknown but still labels quotes REGULAR.
Three regressions fail before the fix. Configuration v2 latches UNKNOWN after any unmodelled
MarketInfo field; extension-only updates fence cached readiness immediately and later
segment-only NORMAL_OPEN cannot clear the state. Unknown raw fields remain preserved.
Same real capture replay now yields **10 UNKNOWN-session quotes**. This conservative fence
can block non-CAS instruments; proper CAS/pre-open, eligibility and transition handling
remain open. Restarting or dropping fields is not qualification. No financial policy,
threshold, dependency or architecture rule is weakened.

**Research observation.** Today's retrieved candles give a descriptive ORB-15 range
₹1,324.00–₹1,336.70 and a first later close above it in the 10:41 IST bar at ₹1,338.20.
Historical availability is UNKNOWN and BAR_START semantics remain unqualified. This is
final-vintage descriptive data, not a point-in-time backtest, past fill or return result.
Active auction capture now exists; regular-market/executable-book qualification and the
previously pending intended-use permission remain open. No paper order was submitted.

Verification:

- Initial new regressions: **3 failed, 4 passed**. Final focused mapper/feed/console/recovery
  batch: **132 passed + 4 subtests / 15.62 seconds**.
- Final configured full suite: **2,281 passed + 115 subtests / 373.48 seconds**.
  Existing three frontend suites plus four new actual-mode cases: **47 passed**.
- Import checker **0 violations**; `mypy domain shared` **46 files passed**. Scoped observer/
  new-test lint/format passes (two files). Existing mapper/server lint retains **35 E501 +
  one I001** with **zero added findings** compared to b310e8e. Global lint/format not rerun;
  baseline debt remains open. Python **3.14.6**, Node **20.20.2**.
- Original frontend style/entry and 66 local artifact hashes pass. Browser verifies original
  command-centre rendering and stage interaction; actual snapshot rendering is regression
  tested. Source hashes and `git diff --check` pass. No Python 3.12, clean-wheel, full-day,
  independent-retention, actual paper execution or operating qualification is established.

**Status and next experiment.** Actual provider observation is working in the original UI.
Paper execution and AI/MCP orchestration are not connected. Qualify CAS/pre-open status and
instrument eligibility, then intraday execution/square-off through the existing harness and
the operator-approved session. Stop on unknown session/eligibility, invalid/stale/crossed
books, missing availability/exit/authority, budget failure or unknown financial effects.
Full contract: `live-market-observation.md`; evidence: `qualification/2026-12-04-live-market-observation/`.
No provider-support message, credential rotation, deployment or paid release is performed.

**Delivery.** Cumulative root-relative source delta against `4d3caf7`:
`/tmp/netos-remediation-4d3caf7-original-frontend-live-data-20261204.zip`. Retain prior
cumulative source/report members at their current bytes, include actual-data count/hash
evidence, and explicitly delete the three temporary standalone live-page files through
`DELETIONS.txt`. Exclude credentials, raw provider data, caches and original local demo
artifacts. Verify CRC, exact membership, current bytes and per-file manifest hashes;
the adjacent `.zip.sha256` records the digest. Actual frontend/source history remains intact.

## 4 December 2026 — ₹10,000 intraday research feasibility (ADR-56)

Starting/verification HEAD: `749edd578f98a769a086ab1e832395432c4e80c7`. Snapshot all
**35** starting dirty/untracked files. Preserve all **24** starting untracked files and
the five starting changed Python sources byte-for-byte; intentionally extend six existing
dirty documentation files and the previously clean product-direction record. No prior
runtime implementation, fee schedule, worksheet, research result or review is rewritten.

**Owner decisions.** This Mac, NetOS internal broker, **₹10,000 virtual capital**, and
**intraday strategy research**. “Semi risky but profitable” is a desired outcome, not
numerical risk approval or an economic result. Record those choices separately from the
proposed ORB-15 rules in `operator-paper-session-proposal.json`. Actual instrument,
operator risk/sizing/operating policies, fee approval, trust, keys and grants remain open.
The owner previously confirmed Upstox permission and active-market capture both pending.

**Bounded experiment.** The current research harness explicitly rejects INTRADAY because
daily square-off is unmodelled. Do not bypass it or reuse monthly momentum for this horizon.
Add `research/intraday_screen.py` and the offline `tools.research_intraday_candidate.py`:
one 15-minute opening-range candidate, canonical data and existing availability-ledger
selection, each minute frozen at its own close plus explicit lag, strict required-minute
validation and no use of ingestion time as source availability. Missing/late/unknown,
premature, wrong-source, adjusted, zero-volume and off-tick required bars block the screen.
Future/revised observations cannot rewrite a consumed prefix or past signal.

Use the unchanged shared intraday CostModel for hypothetical reference-close sizing and
stop/target scenarios. Proposed ₹5,000 exposure, ₹100 modelled trade-loss budget, ₹200
cash reserve and 10-bps sizing stress are research assumptions only. No CandidateTrade,
order, fill, portfolio, P&L run or executable strategy is produced. Declared real inputs
stay unverified. Reports retain input/selected-source hashes, preserve failed inputs and
refuse overwrite. No dependency, packaging or architecture-rule change.

**Result.** Manufactured 49-share example: modelled stop change **−₹88.5345** at 10-bps
adverse slippage per side, **−₹103.27125** at 25 bps, including fees. The larger stress
breaches the proposed ₹100 budget. This is scenario arithmetic, not observed returns or
profitability evidence. Dated report and provenance: `qualification/2026-12-04-intraday-research/`.
The protocol specifies a single candidate, data/split/trial requirements, baselines,
uncertainty, negative outcomes and stop criteria; it is an unattested exploratory draft.
Read-only host observations are recorded; no actual roots, settings or authority are provisioned.

**Verification.** Initial collection failed on a decorator syntax error, then corrected;
initial lint identified closure binding/formatting issues, fixed without suppressions.

- Baseline configured suite: **2,235 passed + 115 subtests / 349.35 seconds**.
- Final configured suite: **2,274 passed + 115 subtests / 330.53 seconds**; no reported
  skips/xfails/errors. Includes **967** remediation tests (separate collection) and
  **39 new cases**. Final focused run: **39 passed / 2.80 seconds**.
- Import checker: **0 violations**. New three Python files pass scoped Ruff lint/format.
  `mypy domain shared`: **46 files passed**. Two new runtime/tool files pass scoped mypy
  with `--follow-imports=silent`; an unrestricted run reports **five imported legacy
  errors** in unchanged `jsonio.py` / `point_in_time.py`, not a clean research typing result.
- Established frontend suites: **43 passed**. Global Ruff still fails with **1,723
  findings / 1,592 E501**; global format check still fails: **86 need formatting /
  394 formatted** in this runtime. No global cleanup or configuration changes.
- Python **3.14.6**, Node **20.20.2**. Synthetic report source hashes, proposal/report JSON,
  local documentation links, preservation checks and `git diff --check` pass. No Python
  3.12, clean-wheel install, actual history/feed, sleep/reboot or operating qualification.

**Next experiment and stop point.** Add a bounded, explicit intraday execution/square-off
contract to the existing offline harness and test its actual public run path: observed
availability before execution, subsequent-price repricing/sizing, stop gaps, adverse
same-bar ambiguity, partial fills, fee/cash/risk accounting, calendar/session boundaries,
forced exits and refusal of overnight/unknown positions. Then evaluate the frozen candidate
on qualified permitted history. Stop on unverifiable/missing data, unqualified price/time/
fee/session semantics, unknown exit/account state, budget failure or exposed holdout.
Full protocol and operator distinction: `intraday-research-proposal.md`.

**Status: exploratory feasibility complete; paper lane remains unqualified.** No strategy
profitability, intraday execution support, operator approval or paid release is established.
No provider/credential/account operation, message, commit/push or deployment is performed.

**Delivery.** Root-relative cumulative delta against `4d3caf7`:
`/tmp/netos-remediation-4d3caf7-intraday-research-20261204.zip`, with SHA-256 manifest and
empty `DELETIONS.txt`. The prior `/tmp` archive is unavailable in this runtime; membership
is rederived from the current tracked baseline delta plus explicit relevant untracked
source/report files. Existing review inputs are preserved in place and excluded from this
delivery. Archive CRC, exact membership, current bytes and manifest hashes are verified;
the adjacent `.zip.sha256` records its digest. No private keys, credentials or caches.

## 4 December 2026 — Operator first-start preflight and operating bounds (F01/F16)

Effective starting HEAD: `749edd578f98a769a086ab1e832395432c4e80c7`. Earlier remediation
was committed externally during initial inspection; this batch makes no commit/push. Preserve
all **14** starting untracked source/report/review inputs. No real provider/account, secret,
operator signing key, deployment or external document is operated. The owner confirms that
**Upstox intended-use permission and an active-market capture are both still pending**.
Evidence class is **SYNTHETIC_ENGINEERING** throughout.

**Implemented (ADR-55).** Add opt-in signed v3 operating policy: explicit session duration,
started-action count, local-fence-to-cancellation latency, journal/monitor reserves, filesystem
free space and four canonical path/device/inode/UID pins. Require current account binding,
captured features and independent supervision. Omission/change cannot reuse the signed
configuration. Extract the sampled clock into an acyclic leaf and bind its source as well.

Add read-only first-start inspection of actual components/dispatch policy, signed authority,
unused account mapping, retained minima, fresh marker/empty broker evidence and local storage
under account -> ledger -> controls guards. Busy writers refuse promptly. Recheck completion;
never claim, repair, initialize or reset evidence. Exclusively create/fsync advisory reports,
with execution/operating qualification fixed false and external gates explicitly unverified.
Repeat critical freshness/authority/storage checks on the runtime owner before claiming it;
a timed-out bootstrap must not later consume the account.

Owner and watchdog enforce OS duration despite frozen injected time; the owner rechecks after
slow permission I/O. Admit at most the declared action count before any new risk intent.
Measure broker/settlement/feed/risk/account/control byte/record headroom, control STOP reserve,
remaining monitor exchanges and root filesystem free space before/after admitted work. Keep
original caps and financial/fee policy. Post-commit denial keeps possible effects and marks
evidence incomplete. Safety cancellation/maintenance never resets or consumes the risk budget.
Keep cancellation confirmation and within-latency status distinct. Record canonical budget
start/action index per DISPATCH; read-only reconstruction checks shape/types/count/elapsed
bound and continuity. Neither monitor receipts nor advisory reports authorize execution.

**Diagnostics and qualification.** Initial collection failed on the missing module. First
preflight run had a test-fixture directory reuse error (14 passed, one failed), corrected by
unique fixture roots. The checker caught an import cycle in direct clock-type validation;
extracting the clock fixed it, with no rule exception. An intermediate combined run failed
six tests that deliberately bypass the dispatcher constructor via `object.__new__`; their
four fixture setups now explicitly select `_budget=None`, retaining every original deadline/
possible-outcome assertion. Subsequent process/preflight run: **69 passed / 45.76 seconds**.

Final new module: **38 passed / 14.18 seconds**, including eight rechained budget-receipt
mutations; missing/changed policy, minima, unsafe roots/files, busy writers and used-account
refusal; duration/action limits; owner-only slow permission checks; pre/post-commit headroom
loss; truthful late cancellation; bootstrap timeout without later account consumption; and
first-start/partial-fill/duplicate/STOP/close with fresh-process read-only reconstruction.

Standalone six-action first-start rehearsal: **1 passed / 1.44 seconds**, with STOP
request-to-observed-cancellation **0.111 seconds**, local-fence-to-cancellation **0.060 seconds**,
unchanged cash/fills/fees and zero duplicate financial effects. Closed account/risk evidence
is complete; a separately launched Python inspector returns reopening false and changes no
journal bytes. These are test bounds/one-host observations, not operating defaults or a
full-day/real-time guarantee. Reports/provenance: `qualification/2026-12-04-operator-preflight/`.

Verification:

- Baseline configured suite: **2,197 passed + 115 subtests / 353.71 seconds**; import
  checker **0 violations**.
- Final configured full suite: **2,235 passed + 115 subtests / 338.65 seconds**, unassisted.
  Includes **928 remediation tests**, confirmed by separate collection, and **38 new cases**.
  No skips, xfails or errors were reported.
- Final import checker **0 violations**. `mypy domain shared`: **46 files passed**; scoped
  mypy on seven runtime modules: **7 files passed**. Nine changed/new Python files pass
  scoped Ruff lint/format. Established frontend tests: **43 passed**, no skips/failures.
- Global Ruff remains **1,723 findings / 1,592 E501**; global format **85 requiring
  formatting / 390 formatted**. Those baseline-wide checks still exit nonzero.
- Python **3.14.6**, Node **20.20.2**. No Python 3.12, wheel-install, actual provider session,
  host reboot/sleep, physical blocked-fsync/power loss or independent retention is qualified.
  Notion is not updated or claimed verified. `git diff --check` passes. All **14** starting
  untracked inputs and **9** snapshotted changed/new Python sources remain byte-identical
  through final verification. Report/source/raw-public-file hashes, documentation links
  and the deliberately incomplete non-executable worksheet validate.

**Status: PARTIALLY COMPLETE — Phase 3.** The local operator-preflight/budget implementation
and bounded synthetic rehearsal are complete. Actual operator inputs/provisioning, host/ACL/
key/retention trust, coherent rollback and the confirmed-pending permission/active-market
feed capture remain open. No operating lane, used-session reopening or paid release is qualified.

**Smallest next experiment and stop point.** Complete the non-executable operator worksheet
with actual host/roots/public-key/minima, instrument/risk/virtual-capital and numeric operating
bounds. Provision/sign outside runtime, then repeat local first-start/STOP/close/read-only
inspection on that host. Resolve Upstox use permission and active-session capture semantics
before connecting it; no provider call or message is made here. Stop on missing/unsafe
evidence, duration/action/headroom exhaustion, invalid required data, unknown state, duplicate
financial effects, financial mismatch or unconfirmed/late cancellation. Preserve evidence and
inspect read-only; never reopen a used account to clear failure. This batch stops before
actual operator/provider qualification. Contract and worksheet: `paper-operator-preflight.md`.

**Cumulative delivery.** `/tmp/netos-remediation-4d3caf7-operator-preflight-20261204.zip`
builds against `4d3caf7`, records starting/verification HEAD `749edd5`, and retains all 37
previous capacity-delta members at their current tested bytes. New operator code, docs,
worksheet and dated JSON evidence are included. Root-relative paths, per-file SHA-256
`MANIFEST.json` and empty `DELETIONS.txt`; no keys, credentials, test context pickle,
caches or historical-review inputs. Final CRC, exact membership, current-byte and manifest-
hash verification passed. The adjacent `.zip.sha256` records the archive hash. No commit/push.

## 3 December 2026 — Phase 3 bounded capacity and STOP qualification (F01/F16)

Starting HEAD: `4d3caf73e0ade94fafed3b1e4a75da3afe811676`, with the prior ADR-53 dirty
implementation intact. Preserve all ten starting untracked source/doc/review inputs. No
commit, push, provider access, real account, credential, deployment or external document
write is performed. Evidence is **SYNTHETIC_ENGINEERING**, using disposable roots, TEST-ONLY
keys and the actual v3-supervised composition.

**Reproduced defects and implementation (ADR-54).** The initial absent-runner collection
failed. The original 12-cycle/60-action profile failed predeclared limits: 31.736 seconds,
173,768,704 bytes peak-RSS growth and cancellation unconfirmed within two seconds. A new
regression reproduced identical settlement checkpoints consuming capacity. Validate ownership/
durable bytes first, then reuse only an exactly identical broker/lifecycle/portfolio state.
Changed broker heads still append and existing history stays intact. The intermediate run
reduced peak growth to 79,151,104 bytes but still failed STOP; both failed reports remain.

A two-order regression reproduced per-order durable cancellation overhead. Add one owner-only
`CANCEL_ALL` INTENT/EFFECT around existing per-order cancellations and reconcile afterward.
No fills, expiry heartbeat, new risk or fee/cap change is introduced. Complete batch recovery
retains partial fills and all cancellations. Interruption between cancellations leaves an
open intent and refuses reconstruction. Broker policy v2 and broker/settlement source hashes
are bound into new signed artifacts; historical artifacts are not upgraded. A test-side
reference to a nonexistent recovery-view accessor failed, then was corrected to assert
recovered lifecycle histories; runtime behavior was not relaxed. The shared atomic serializer
was measured and left unchanged.

The new development tool requires explicit plan bounds and a new output root. It records
journal byte/record caps, owner high-water RSS growth, whole-run wall time, duplicate effects,
idle byte conservation, independent STOP append commitment/fence/cancellation and closed
account reconstruction. Test keys are outside retained output and deleted after cleanup.
Unexpected inspection errors, tiny wall/STOP budgets and existing-output overwrite attempts
refuse. Capacity PASS is expected refusal evidence; incomplete accounting remains refused.

**Final standalone profiles** (original limits retained; source and reports under
`qualification/2026-12-03-paper-capacity/`):

- Normal: **PASS**, 12 cycles / 60 actions / 11 fills, **27.846 seconds** total. STOP commit
  **0.041 s**, fence **0.090 s**, cancellation **1.045 s**, all within the two-second test
  budget. Peak-RSS growth **73,203,712 bytes** against 128 MiB; zero duplicate financial
  effects; idle journal hashes unchanged. Account reconstructs read-only; reopening refuses.
  Final record counts broker **74**, settlement **83**, feed **96**, risk **122**, account
  **125**. Largest journal is settlement **2,415,886 bytes**, below its 16 MiB cap.
- Monitor quota 40: **PASS: expected refusal**, 5 completed assessments / **0.561 seconds**;
  terminal `CAPACITY`, unchanged finances, incomplete account inspection and reopening refused.
- Actual risk quota: **PASS: expected refusal**, **256 assessments / 53.583 seconds**. Both
  risk and feed reach **512 records**; next risk intent refuses without changing finances.
  Account evidence stays incomplete; reopening refuses. No quota is raised or history pruned.

The normal profile's 2.155 actions/s includes startup, STOP, reconstruction and cleanup;
it is not an operating throughput rating. RSS is owner high-water increase, not current
memory/leak or monitor memory. No full-day/session envelope is inferred from these samples.

Verification:

- Baseline configured suite: **2,174 passed + 115 subtests / 290.20 seconds**; import
  checker **0 violations**. New checkpoint and batch regressions failed before their fixes.
- Focused storage/execution/settlement/account run: **134 passed / 21.34 seconds**. Final
  storage module including TTL cancellation semantics: **8 passed / 0.86 seconds**.
- Final configured full suite: **2,197 passed + 115 subtests / 321.64 seconds**, unassisted.
  Includes **890 remediation tests**, confirmed by separate collection, and **23 new cases**
  (15 capacity-tool, 8 storage/batch cases). No skips, xfails or errors were reported.
- Import checker **0 violations**. `mypy domain shared`: **46 files passed**; scoped
  mypy on four changed runtime/tool modules: **4 files passed**. Six changed/new Python
  files pass scoped Ruff lint/format. Established frontend suites **43 passed**, no skips.
  Global Ruff remains **1,723 findings / 1,592 E501**; format baseline **85 requiring
  formatting / 385 formatted**. Global lint/format therefore still exit nonzero.
- Python **3.14.6**, Node **20.20.2**. No Python 3.12, wheel-install, actual provider,
  host sleep/reboot, physical blocked-fsync or power-loss qualification. Notion is not
  updated or claimed verified. `git diff --check` passes. All ten starting untracked inputs
  and all 25 snapshotted runtime/tool/test sources remain byte-identical through the final
  run. Report/public-file checksums, new documentation links and final source hashes verify.

**Status: PARTIALLY COMPLETE — Phase 3.** The bounded synthetic capacity/STOP experiment
is complete, including its measured fixes. No operating lane or paid service is qualified.
Trusted host/root/key provisioning and independent retention, coherent rollback/recovery,
an actual operator envelope and active-session feed permission/quality remain open. Used
accounts remain non-executable. Historical records and fee/financial policies are preserved.

**Smallest next experiment and stop point.** Prepare an operator-bound first-session
preflight on the intended host with explicit instrument/risk/time/action/storage/latency
limits and independent retained minima; demonstrate first-start, STOP, close and read-only
fresh-process reconstruction. Qualify the selected feed's active-session semantics and
permission separately before connecting it. Stop on unsafe/missing receipts, cap/headroom
breach, unknown state, invalid required data, duplicate effects, financial mismatch, STOP
budget breach or unconfirmed cancellation. Preserve evidence; never reopen a used account
to clear a failure. The internal broker is the initial India paper venue; a new external
broker is unnecessary for this step. This batch stops before operating/provider qualification.

**Cumulative delivery.** `/tmp/netos-remediation-4d3caf7-paper-capacity-20261203.zip`
contains the previous ADR-53 delta's 24 source members at their current tested bytes plus
this batch's code, docs and dated JSON reports. It uses root-relative paths, a per-file SHA-256
manifest and empty `DELETIONS.txt`; no secrets, private keys, caches or historical-review
inputs are included. The adjacent `.zip.sha256` contains the archive hash. Final CRC, exact
membership, current-byte and all manifest-hash verification passed: **37 source/report files**
plus the manifest and deletion list. All 24 previous source members are retained. No commit/
push is made.

## 3 December 2026 — Phase 3 deny-only runtime supervision (F01/F16)

Starting implementation baseline: `4d3caf73e0ade94fafed3b1e4a75da3afe811676`.
Preserve the existing final-result progress edit and all seven pre-existing untracked
account-doc/decision-test/historical-review inputs. This batch makes no commit/push and
operates no real account, provider, credential, signing-key distribution, release or deployment.
All tests use synthetic data, TEST-ONLY temporary keys/roots and disposable child processes.

**Established omissions and regression.** ADR-52 provided synthetic parent supervision,
not a runtime denial transport. New acceptance collection failed on the absent module.
A direct FreshPaperSession regression then demonstrated that signed supervision policy
could be composed with an ordinary clock and no bound monitor; it failed before the fix.

**Implemented (ADR-53).** Add a stdlib-only independent POSIX monitor with inherited
anonymous pipes and public exact identity/configuration binding. Opt-in signed dispatch v3 pins
receipt root/device/inode, source, channel identity, progress/response bounds and exchange
capacity. The monitor receives no supplied private key, broker object or account/ledger lease.
Claim one process/session/sampled-clock capability and require it during direct composition
and each permission boundary. Omitting/changing it cannot reuse the signed v3 configuration.
Keep legacy policy paths explicit; do not upgrade or rewrite grants or historical artifacts.

Bound frames, total round-trip/lock time and exact sequence/random-challenge acknowledgment.
Replay, other-session/invalid/duplicate/oversized/trickled messages, EOF, timeout, monitor
failure and capacity exhaustion poison admission. BEGIN establishes one active deadline;
IDLE/CHECK traffic cannot extend it. Recheck ordinary operator controls after transport;
keep all existing STOP/expiry/clock/quote/risk/sizing/pending/account gates. After evidence
commits, verify monitor and END then recheck permission within the original owner budget.
Preserve actual effects and `outcome_may_exist=True` after post-commit loss.

Exclusively create/fsync a single-use START binding and a terminal denial observation in a
separate root. Retain bounded files without reset, overwrite, rotation or pruning. A failed
write/monitor death invents no receipt or cleanup. Read-only receipt inspection verifies
binding/root/schema/digest and always returns cancellation/reopening false. V3 risk receipts
retain exact CHECK evidence; reconstruction verifies its binding, shape, digest, integer
capacity and sequence progression, preserving the existing physical-time/signed-window checks.
Only the original writer may cancel through intact accounting. No lease borrowing, automatic
restart, second writer, migration or used-account reopening is introduced.

**Qualification.** Normal synthetic submissions, partial fills, duplicate conservation and
closed-account reconstruction pass through the supervised composition. Operator STOP overrides
a healthy monitor. Whole-owner kernel-confirmed SIGSTOP leaves both ownership locks and
histories intact while the independent runtime monitor durably records timeout; resumption
refuses late success. SIGKILL after partial fills yields only a disconnection observation.
Monitor death/stall, active deadline despite watchdog messages, replay/invalid frames,
capacity, root replacement, failed/unsafe receipts, post-commit uncertainty and six rechained
receipt mutations are exercised. Direct composition without the signed capability refuses.

An intermediate pipe-test run exposed a missing private test-helper import; corrected
without changing protocol behavior.
An older process test reproduced an unbounded test-side STOP append: SIGSTOP can also freeze
a watchdog holding a shared control lock, even when the worker is outside that lock. Resumed
only the disposable stuck child to release the test. The test now runs the STOP writer
separately, distinguishes pending from committed STOP and expires the original action/
heartbeat budget before resumption if needed. No runtime time bound or accounting assertion
is relaxed. The initial combined run (82 cases) included that manual test-child release;
its 141.81-second result is diagnostic, not the final unassisted qualification below.
Final ownership review reproduced a forked claim waiting on an inherited lock before
checking PID. A disposable fork acceptance test failed, then the claim was changed to reject
the process mismatch before touching that lock. The first full run was intentionally
interrupted for this correction and is not a qualification result.
The interrupted full run also failed the established no-network-import test on `socket`,
even though only local IPC was used. Replaced the transport with anonymous nonblocking pipes
and bounded select/read/write; preserved the test and network-free execution contract.
The import checker initially rejected a direct simulation-to-governance identity import;
used the existing read-only execution boundary instead, with no architecture-rule exception.

Verification:

- Before implementation: configured baseline **2,131 passed + 115 subtests / 242.96 seconds**;
  import checker **0 violations**. Initial absent-module collection and direct-capability
  regression failed as described above.
- Before the final pipe change, the new monitor module passed **43 tests / 24.24 seconds**
  after the fork correction (42 cases had previously passed / 24.23 seconds). Updated
  existing process module:
  **40 passed / 39.38 seconds**, unassisted after the bounded STOP-writer correction.
  Earlier transport/dispatcher/risk run: **85 passed / 35.93 seconds**, before final gates.
- Final pipe transport plus existing Slice 6 isolation suite: **53 passed + 18 subtests /
  25.02 seconds**, including all **43 new monitor cases**.
- Final full suite: **2,174 passed + 115 subtests / 257.32 seconds**. Includes
  all **867 remediation tests** and **43 new monitor cases**, with collection confirmed.
  The final run completed unassisted on the pipe implementation and corrected ownership/
  STOP-writer checks..
- Import checker **0 violations**. `mypy domain shared`: **46 files passed**; scoped
  `mypy --follow-imports=silent` on five runtime modules: **5 files passed**. Eight changed/
  new runtime/test files pass scoped Ruff lint/format. Established frontend Node suites:
  **43 passed**, no skips/failures. Global Ruff remains **1,723 findings / 1,592 E501**;
  global format **85 files requiring formatting / 381 formatted**. `git diff --check` passes; the
  seven starting untracked inputs are byte-identical. Archive CRC/membership/hash/current-
  byte verification passed before delivery. Python 3.14.6, Node 20.20.2.
  No Python 3.12, clean-wheel, provider session, host sleep/reboot or power-loss claim.

**Status: PARTIALLY COMPLETE — Phase 3.** Runtime deny-only supervision is implemented
and exercised on local synthetic POSIX fixtures. Same-user processes/checksums are not
OS isolation, authenticated independent storage or timestamp attestation. Deployment trust,
independent receipt retention, coherent rollback/recovery policy, operating capacity and
actual feed/history qualification remain open. No operating lane or paid service is qualified;
used-session reopening remains blocked. Fee/financial policy and historical inputs are intact.

Next experiment: a bounded synthetic soak through this exact composition, measuring exchange/
event rates, journal bytes, monitor capacity and STOP latency against explicit test bounds.
Stop on missing receipts, duplicate effects, resource-cap breaches, pending STOP reported as
committed, or any used-session reopening. This supplies capacity/runbook evidence without
inventing production limits. Provider permitted-use and active-session qualification continue
as separate operating prerequisites; no provider access was performed in this batch.

Delivery: `/tmp/netos-remediation-4d3caf7-deny-supervisor-20261203.zip`, root-relative
cumulative delta against the untagged baseline above, preserving all 21 prior archive source
members at current bytes. Manifest records baseline/current HEAD, exact membership, per-file
hashes and prior archive hash; `DELETIONS.txt` is empty and historical review inputs remain
excluded. Verify CRC, safe paths, all retained members and exact checkout bytes. Adjacent
`.zip.sha256` records the digest. Provisioning/transport/receipt limits: `paper-deny-supervisor.md`.


## 3 December 2026 — Phase 3 OS-clock fencing and process fault qualification (F01/F16/F04)

Effective implementation baseline: `90ba1c4a737a1db000f1b5cabe0954263906b927`.
HEAD advanced externally from `2161a26` during initial inspection, committing the earlier
tracked account work. During verification, external commits advanced HEAD to
`4d3caf73e0ade94fafed3b1e4a75da3afe811676`, retaining this implementation. This batch made
no commit/push; the final result-record edit is subsequent to that HEAD. All ten pre-existing untracked files
(account modules/docs/tests, decision-trace tests and five review inputs) remain byte-identical
to the starting inventory. Checks cover this working tree. No real account/operator-session,
provider, credential, deployment, release or production process was operated.

**Reproduced gaps.** Four initial new contract tests failed: frozen injected clocks could
hide owner real elapsed time, slow permission work, final market-validation delay and active
action age when caller/watchdog did not run first. Later failing regressions established
late local-effect acknowledgment, idle process-suspension gap and delayed heartbeat renewal.
Final review added three failing post-commit fence/expiry/clock cases: the default
DispatchBlocked flag could incorrectly report no possible outcome after an effect.
A SIGSTOP test observed only DISPATCHER_CLOSED after resumption, rather than an elapsed-time
fence: the idle watchdog had silently renewed frozen injected time before shutdown.

**Implemented.** ADR-52 binds `paper-dispatch-policy-v2`, stdlib `time.monotonic` and changed
source into signed actual data configuration. Sample OS time before initial clock I/O and
check the same explicit action budget before/after permission work, final market validation,
receipt buffering and final evidence acknowledgment. Recheck current authority after local
and external commits without extending the completed risk pair. Track OS active-action,
successful-heartbeat age and probe/wait duration; a suspended process or frozen injected
clocks cannot renew a missed budget. Preserve all existing UTC/injected-clock/STOP/expiry/
quote/risk/sizing/pending/account/ownership gates. No operating interval or financial policy
was selected. Existing policies/artifacts are not silently upgraded, rewritten or reopened.

Record three canonical finite hexadecimal OS-monotonic samples per v2 DISPATCH receipt.
Read-only reconstruction verifies exact schema, ordering, strict signed budget, constant
start and non-regressing checks within an action, then progression across actions. Rechained
missing/boolean/nonfinite/noncanonical/expired/changed-start/regressing evidence refuses
qualification even with only a genesis risk minimum. These remain local clock observations,
not independent attestation or OS isolation. Late acknowledgment keeps actual effects and
incomplete evidence. Every post-commit DispatchBlocked now retains `outcome_may_exist=True`;
timeout does not prove zero execution or completed cancellation.

**Independent synthetic process matrix.** Disposable child receives public context and
signed scope; the independent parent retains only a temporary TEST-ONLY operator signing
key. Pause at idle, strategy, owner control probe, external INTENT, broker PLACE INTENT,
fill-cost work, local risk EFFECT and external account EFFECT. Confirm SIGSTOP with the
kernel, independently wait beyond the explicit test bound, verify both account/ledger locks
and byte-identical histories, then resume the same child. Check late-success refusal and
financial conservation. Parent STOP during idle pending/partial-fill or pre-permission
work is rechecked by the resumed owner; only it confirms safe cancellation. Historical
closed-account inspection remains read-only and non-executable.

SIGKILL during idle partial fill, strategy, broker intent, fill cost and local/external
effects preserves the used claim. Complete lower accounting reconstructs without duplicate
effects; open broker intents and incomplete account closure refuse qualification. A STOP
writer blocked by a held shared control lock is explicitly uncommitted; killing only that
disposable child releases the lock so STOP can commit, without manufacturing cancellation.
No test supervisor steals a lease, resets history or restarts an account. These are pauses
at Python storage/control boundaries, not real blocked kernel fsync, power loss or broker
operation. No deployable production supervisor or signing-key distribution policy is added.

Verification (synthetic/offline, TEST-ONLY temporary keys/data and disposable child PIDs):

- `.venv/bin/python -m pytest -q`: **2,131 passed + 115 subtests**, **260.14 seconds**.
  Includes all **824 remediation tests** and **40 new supervision cases**, confirmed by
  final collection. The final suite covers the corrected post-commit outcome semantics.
- Combined process/dispatcher/risk-memory/account/decision-trace/fresh-session regression
  command: **250 passed / 113.72 seconds**, including all **37 new supervision cases**.
  That run preceded three final post-commit outcome-flag regressions, which passed separately
  (**3 passed / 0.11 seconds**) after correction. Final collection confirms **824 remediation
  tests**, including all **40 new supervision cases**. Before the final idle-heartbeat
  additions, new module alone passed **35 tests / 36.20 seconds**; an earlier process/guard
  subset passed **24 tests / 32.66 seconds**. Before the final outcome-flag correction, an
  intermediate full suite passed **2,128 tests + 115 subtests / 247.72 seconds**. No final
  40-case module-only or latest complete remediation-only execution is claimed; the final full suite covers those cases.
- Initial new receipt verification incorrectly compared a repeated action start against a
  previous check within that same action; corrected the distinction between check ordering
  and new-action start ordering. A receipt-sink test initially used an incomplete mock window;
  it now uses the actual typed authority-window contract. An intermediate parallel focused
  run hit the existing two-second synthetic caller timeout; its isolated rerun passed,
  followed by the sequential 250-case result above. No configured time bound was relaxed.
- Import checker **0 violations**. `mypy domain shared`: **46 files passed**. Scoped
  `mypy --follow-imports=silent` on both modified runtime modules: **2 files passed**.
  Three established frontend Node suites: **43 passed**, no failures/skips. Four modified/
  new runtime/test/helper files pass scoped Ruff lint/format. Global Ruff remains **1,723
  findings (1,592 E501)**; global format **85 files requiring formatting / 378 formatted**.
  `git diff --check` passes. Python **3.14.6**, Node **20.20.2**. Python 3.12, clean-wheel,
  real provider/session, host sleep/reboot and power-loss qualification were not performed.

**Status: PARTIALLY COMPLETE — Phase 3.** Owner OS-clock fencing and the exercised process
fault matrix are implemented/qualified on synthetic local POSIX fixtures. Production
external supervision/denial transport and independently retained receipts, trusted account/
key/root/permission/clock provisioning, coherent rollback of all trusted roots, operational
capacity and provider/history qualification remain open. Used-session reopening stays
blocked; no operating lane or paid service is qualified. Fee/financial policies, historical
results and previous evidence files are preserved.

Next experiment: prototype an operator-bound deny-only external supervision channel with
bounded heartbeat progress and durable stop receipts. Supply no signing key, execution
access, borrowed lease or automatic restart. Stop if replayed/stale progress can clear a
fence, a replacement process adopts a used account/session, or monitor death is reported
as confirmed cleanup.

Delivery: `/tmp/netos-remediation-90ba1c4-process-supervision-20261203.zip`, root-relative
cumulative delta against the actual untagged baseline above, retaining every prior account-
binding archive source member at its current bytes. Manifest records baseline, exact
membership and per-file hashes; unchanged historical review inputs remain excluded and
`DELETIONS.txt` is empty. Verify CRC, safe paths, prior membership and exact current bytes.
Adjacent `.zip.sha256` records the archive digest. API, precise matrix, v2 provisioning and
trust limits: `paper-process-supervision.md`.

## 3 December 2026 — Phase 3 operator account/root binding and retained receipts (F01/F16)

Started/finished at unchanged HEAD `2161a269987fea06931a9bc28b94683d35b72aa2`.
The prior runtime changes recorded against `3340be0` are now committed in this checkout;
the older entries remain historical evidence. Preserved the pre-existing untracked
`docs/reviews/` inputs and `tests/remediation/test_paper_decision_trace.py`. This batch is
uncommitted and checks cover the working tree. No commit/push, provider call, credential,
real account/operator-session, deployment or release operation was performed.

**Established omission.** ADR-50 protected one supplied ledger directory, but a different
root with the same account label could start separate empty risk state. Initial new
acceptance collection failed on the absent account-binding module.

**Implemented.** ADR-51 adds concrete opt-in AccountLedgerPolicy to the signed data artifact,
binding canonical disjoint registry/ledger paths, account/currency, operator public-key
identity and the account implementation. Provision an already operator-signed immutable
mapping to the exact session/configuration identity and ledger device/inode. One registry
slot per account/currency is independent of session, key, operator or directory. Runtime
holds only the public verification key. Removing/changing the policy cannot reuse its grant.

Hold a nonblocking process/thread/inode-bound account lock before ledger/control locks.
Require a retained AccountHead minimum and persist START before ledger acquisition; a used
claim cannot reset or reopen, even after bootstrap failure. Record initial four-head
BOOTSTRAP, external INTENT before each local risk action, EFFECT after its complete local
commit and before acknowledgment, and CLOSE after final reconciliation/ledger close. Check
account evidence during owner permission checks. Preserve independent read-only watchdog
behavior and no-op heartbeat conservation. Strict direct fresh composition requires its
account capability; legacy policy-free paths cannot claim account-binding qualification.

Read-only account inspection verifies the signature/chain/minimum and requires a completed
CLOSE. Independently reconstruct all four local histories and captured decision provenance
using account-derived minima, then verify every external prefix, original action and exact
final suffix. Keep account ownership across reconstruction and the final guarded local
re-read. Return immutable account/risk evidence with execution reopening false. Missing,
changed, corrupt, unsafe or incomplete histories refuse qualification. Retain uncertainty
after a local effect without its external effect; owner safety cancellation through usable
accounting does not repair missing account evidence. A failed final receipt is visible in
status even when the writer exited. Bound actual encoded bytes to 2 MiB, 1,024 records and
16 KiB/record; reserve both action records plus close before beginning. Never prune/rotate.

Verification (synthetic/offline, temporary TEST-ONLY keys/data):

- `.venv/bin/python -m pytest -q`: **2,091 passed + 115 subtests**, **191.38 seconds**.
  Includes all **784 remediation tests**, **44 new account-binding cases**, with counts
  confirmed by collection. No latest remediation-only or 44-case module-only execution is
  claimed. Before adding the combined account/captured-feature case, the account module
  passed **43 tests / 11.45 seconds**. Existing dispatcher/risk-memory/decision-trace/fresh-
  session integration modules passed **169 tests / 54.96 seconds** before the final added
  acceptance cases; the final full suite covers those modules again.
- Second root/session and competing writer refusal, direct capability/omitted-policy gates,
  signed configuration changes, coherent local-ledger rollback with retained account claim,
  external-store rollback against retained receipt, semantic/rechained tampering even with
  only genesis minimum, byte/record capacity without pruning, missing/corrupt/duplicate/
  oversized/symlink/directory/FIFO evidence, replaced lock/registry/ledger, sticky poisoning,
  external intent/effect/final-receipt write failures and failed bootstrap. Pending-order
  safety cancellation remains separately checked; unusable ledger ownership cannot confirm it.
- Actual partial fills and duplicate liquidity, STOP during partial fill, no-op heartbeat
  conservation and combined strict captured-feature/account trace reconstruction. A separate
  Python process is excluded from the account lock; a fresh inspector reproduces the evidence
  hash. SIGKILL after the local decision effect and before the external account effect leaves
  a pending account intent, blocks a fresh owner and refuses complete account inspection.
  Historical inspection after STOP preserves all local/account file bytes.
- Storage-replacement tests initially expected only ownership exceptions; the existing
  broker correctly wrapped ledger replacement as ExecutionDurabilityError. Accept that
  established refusal type without relaxing the ownership guard. Intermediate test authoring
  runs also exposed missing test imports; corrected before the final passing suite.
- Import checker **0 violations**. `mypy domain shared`: **46 files passed**. Scoped
  `mypy --follow-imports=silent` on all seven changed/new runtime modules: **7 files passed**.
  Three established Node suites: **43 passed**, no failures/skips. All eight changed/new
  runtime/test files pass scoped Ruff lint/format. Global Ruff remains **1,723 findings
  (1,592 E501)**; global format remains **85 files requiring formatting / 374 formatted**.
  `git diff --check` passes. Python **3.14.6**, Node **20.20.2**; Python 3.12 and clean-wheel
  qualification were not performed. Financial/fee policy and historic evidence are unchanged.

**Status: PARTIALLY COMPLETE — Phase 3.** Account/root binding and retained action receipts
are implemented for the opt-in pinned operator registry. The actual account label/namespace,
key/root/permission/clock provisioning and independent retention of current receipts remain
operator/deployment inputs. Separate local storage is not independent timestamp attestation,
remote verification or OS isolation. Coherent rollback of every trusted root and receipt,
explicit account migration/recovery policy, external supervision, operating capacity and
provider/history qualification remain open. Used-session reopening stays blocked; no
operating lane or paid service is qualified.

Next experiment: exercise an independent process supervisor against synthetic owner SIGSTOP,
SIGKILL and delayed storage/control work. Preserve account/ledger locks and uncertainty;
resume must recheck STOP/deadlines before new effects. Stop if supervision admits a second
writer, invents confirmed cancellation, changes durable history or turns incomplete evidence
into an execution permit. Choose no production limits or real-session operation from it.

Delivery: `/tmp/netos-remediation-2161a26-account-binding-20261203.zip`, root-relative delta
against the actual untagged HEAD above. Includes this batch and the preserved pre-existing
decision-trace regression module needed to reproduce the configured suite; unchanged untracked
historical review inputs are excluded. Manifest records exact membership/per-file hashes;
`DELETIONS.txt` is empty. Verify CRC, safe paths and exact current file bytes. Adjacent
`.zip.sha256` records the archive digest. API/provisioning/trust limits: `paper-account-binding.md`.

## 3 December 2026 — Phase 3 captured-observation features and complete decision traces (F01/F16/F12)

Started/finished at unchanged HEAD `3340be0d1ffd4cf8eaac47c2b931ffd8bc355c97`.
Preserved all earlier dirty/untracked work; all five historical review files remain byte-
identical to the prior cumulative delta. Changes remain uncommitted and checks cover this
working tree. No commit/push, provider, credential, deployment, release or real operator-
session operation was performed.

**Established omission.** ADR-49 reconstructed observed risk memory but accepted caller
snapshots/factories and did not retain every candidate, risk veto, sizing input/result and
no-trade outcome. Initial test collection failed on the absent captured-feature module.

**Implemented.** ADR-50 adds concrete CapturedFeaturePolicy to the signed data artifact,
including explicit context/momentum, staleness/history bounds and local feature/model/helper/
decision implementation fingerprints. `decide_captured()` builds features on the owner from
the checked feed prefix's quality-accepted canonical observations. Require event, availability,
ingestion, publication and processing time at/before the cycle. Retain exact input/observation
hashes, accepted revisions, selected sources, content-derived versions and snapshots; reject
ambiguous providers for one instrument/event and capacity exhaustion without pruning.
Late/rejected/duplicate revisions cannot enter features. Do not synthesize bars from quotes
or provider candles. Strict sessions refuse caller snapshots/factories; legacy compatibility
sessions cannot claim captured-feature provenance. Current startup inspection now accepts
the actual signed dispatch/feature policies while retaining its no-reopening result.

Within the existing durable risk action pair, capture FEATURES, complete ordered CANDIDATES,
every EVALUATION (risk context/checks/verdict, signed cap, sizing inputs/result or absent sizing
after veto) and final DECISIONS/submission links. Preserve empty candidates, HOLD, explicit
sizing no-trade reasons and duplicate-not-resent outcomes. Record evaluation before an order
can be submitted and commit the full action effect before acknowledgment. Existing pending,
physical gate, STOP/TTL, consumed-liquidity and accounting behavior remains enforced.

Read-only reconstruction retains ledger/control locks, verifies all histories and four
external minima, independently rebuilds source features and actual strategy output, derives
portfolio/marks/pending/peak/latch/rate context from verified prefixes, and re-runs risk/capping/
sizing. Compare exact typed evidence, original request bindings and complete per-candidate
coverage. Return immutable trace bytes and local captured-feature provenance metadata,
never execution. Missing/forged vetoes or incomplete cycles refuse reconstruction; a crash
after effects cannot fabricate a successful no-trade record or reopen the used root.

Verification (synthetic/offline, temporary TEST-ONLY keys/data):

- `.venv/bin/python -m pytest -q`: **2,047 passed + 115 subtests**, **191.64 seconds**.
  Includes all **740 remediation tests**, with **50 new decision-provenance cases**; counts
  confirmed by collection. Before adding the final startup-policy case, combined decision/
  risk-memory/dispatcher/fresh-session tests: **168 passed / 60.44 seconds**. The added startup
  case passed separately (**1 passed / 0.58 seconds**) and in the final full suite. No latest
  remediation-only or 50-case module-only execution is claimed.
- Accepted corrections affect only later traces; late revisions stay excluded; independent
  source-time guards and ambiguous-provider refusal; raw snapshots/factory refusal; actual
  risk veto and every check retained; sizing no-trade and empty candidate output; stale
  features; missing momentum history and two synthetic observation periods; multiple
  candidates preserve the first order's pending reservation in the next risk context;
  partial fills, duplicate liquidity and conservative duplicate-not-resent rate memory.
- Rechained semantic tampering with feature/candidate/evaluation/final records, source hashes,
  snapshots, risk context/checks, quantities and veto removal is refused even with only a
  genesis risk minimum. Trace failures before/after submission fence risk, preserve incomplete
  evidence and permit owner safety cancellation. History capacity never prunes to authorize
  an order. A fresh Python inspector reproduces qualified local traces. SIGKILL after decision
  effects but before risk commit leaves inspection/reopening blocked. Historical inspection
  after STOP preserves every ledger byte. Changed feature configuration cannot reuse a grant.
- Synthetic fixtures initially hit existing heartbeat, lag and momentum-feature-identity
  checks. Correct their explicit test clocks/policies and align feature/strategy configuration;
  do not relax those guards or select production limits. Financial/fee policy is unchanged.
- Import checker **0 violations**. `mypy domain shared`: **46 files passed**. Scoped
  `mypy --follow-imports=silent` on six changed runtime modules: **6 files passed**. Three
  established Node suites: **43 passed**, no failures/skips. Nine changed runtime/test files
  pass Ruff lint/format. Global Ruff still fails: **1,723 findings (1,592 E501)**; global
  formatting: **85 files need formatting / 371 already formatted**. `git diff --check` passes.
  Runtime remains Python **3.14.6**; no Python 3.12 or clean-wheel qualification was performed.

**Status: PARTIALLY COMPLETE — Phase 3.** Local captured-observation feature provenance and
complete successful-cycle decision traces are implemented for the opt-in policy. This does
not independently attest declared source times, provider normalization/bar finalization or
long-term corporate-action history. Stateful/external custom strategies can fail deterministic
reconstruction. Clock provisioning, coherent rollback of every trusted root/receipt, account/
root mapping, external process supervision and operating capacity/qualification remain open.
Used-session reopening stays blocked; no operating lane or paid service is qualified.

Next experiment: enforce an operator-owned account-to-ledger binding with externally retained
restart receipts, keeping used-session reopening blocked. Stop if a second root can reset
the same account's risk state, two writers can claim one binding, rollback passes retained
receipts or incomplete evidence grants execution permission.

Delivery: `/tmp/netos-remediation-3340be0-decision-traces-20261203.zip`, root-relative cumulative
delta against the untagged HEAD above, retaining all prior delta source members. Manifest
records baseline, exact inclusion and per-file hashes; `DELETIONS.txt` remains empty. Verify
CRC, safe paths, prior membership and exact current file bytes. Adjacent `.zip.sha256` records
the archive digest. API, provisioning, replay and source limits: `paper-decision-provenance.md`.

## 3 December 2026 — Phase 3 durable observed risk memory and dispatch receipts (F01/F16/F08)

Started/finished at unchanged HEAD `3340be0d1ffd4cf8eaac47c2b931ffd8bc355c97`.
All earlier dirty/untracked work and historical inputs are preserved. Changes remain
uncommitted; evidence covers this working tree. No commit/push, provider, credential,
deployment, release or real operator-session operation was performed.

**Established omission.** ADR-48 retained peak/latch/rate/universe state only in memory;
dispatch timing policy was an unsigned bootstrap input and physical checks had no durable
receipt. Initial acceptance collection failed because the risk-memory inspector was absent.

**Implemented.** ADR-49 binds actual dispatcher timing bounds and dispatcher/session/risk-
journal source fingerprints into the signed data artifact. Provision the derived policy
before signing; older dispatcher grants without it cannot be silently adopted. The owner
creates a bounded risk journal after fresh bootstrap, persists action INTENT before feature
factory/action work and commits EFFECT before acknowledging success. Record observed equity,
rolling submission-rate updates, signed-universe memory and successful physical gate checks
with UTC/monotonic samples, control head/key/scope/window and cross-journal heads. No-op
watchdog polls conserve all four journals. TTL and cancellation actions record their effects.

`inspect_risk_memory` retains one exclusive recovery guard and a shared verified-control
lock. Reconstruct fresh broker/lifecycle/portfolio/feed/quality/consumed-quote objects first;
then independently replay broker/feed prefixes to derive eligible marks and equity for each
recorded valuation. Derive peak/latch with the bound risk engine, rate history from configured
window/submission events, and universe version/membership from signed scope. Check required
valuation coverage, original action budgets, physical-clock order, exact historical signed
windows, every broker placement, external minima and complete final cross-journal coverage.
Current STOP/revocation does not prevent historical inspection or grant execution permission.

Return immutable evidence with four heads and `execution_reopen_allowed=False`. Require
external minimum receipts for all four histories. Open intents, corrupt/unsafe files,
checkpoint/semantic mismatches, omitted suffixes and rollback relative to retained receipts
refuse reconstruction. Risk write/capacity failures fence new risk while allowing the owner
to attempt safety cancellation through intact accounting. Cleanup cannot repair missing risk
evidence; completeness and cancellation confirmation stay separate. Bound the file to 16 MiB,
512 records, 1 MiB/record and 256 buffered events/action; reserve both action records before
starting. No pruning, rotation, adoption or reopening is introduced.

Verification (synthetic/offline, temporary TEST-ONLY keys/data):

- `.venv/bin/python -m pytest -q`: **1,997 passed + 115 subtests**, **161.76 seconds**.
  This includes all **690 remediation tests**, **42 new risk-memory cases** and the existing
  **31 dispatcher cases**; counts verified by collection. No separate latest remediation-
  only or new-module-only execution is claimed. Final combined risk-memory/dispatcher run,
  after extending capacity coverage to cancel an existing pending order and reject its
  uncovered cleanup suffix: **73 passed / 32.30 seconds**. Earlier dispatcher integration run:
  **31 passed / 13.49 seconds**; intermediate risk cases **40 passed / 18.52 seconds**.
- Fresh broker/feed replay preserves a higher observed peak and a drawdown latch after price
  recovery; immutable rate/universe evidence; owner exclusion and used-root refusal; historical
  STOP/revocation/expiry; forged checkpoint/equity/rate/window/scope/clock/anchor/schema records;
  removed dispatch/valuation evidence; missing files; duplicate JSON, directory/symlink/FIFO,
  corrupt/open intent; coherent tail rollback and uncovered cleanup suffix. Intent/effect disk
  failure fences new risk while separate accounting inspection remains possible; capacity
  exhaustion does not prune or prevent known-order safety cancellation.
- A new Python process reproduces the evidence digest. A separate child is SIGKILLed after
  decision effects and before risk commit; fresh inspection refuses the open risk intent and
  used-root acquisition stays blocked. Repeated inspection leaves all ledger bytes unchanged.
  The peak fixture initially exceeded pending-buy cash at its repriced mark and was correctly
  refused; it now expires the remainder using explicit synthetic TTL before repricing, with a
  test-only drawdown threshold. No production numeric or fee policy was changed.
- Import checker **0 violations**. `mypy domain shared`: **46 files passed**. Scoped
  `mypy --follow-imports=silent` on the six changed runtime modules: **6 files passed**.
  Three established Node suites: **43 passed**, no failures/skips. Eight changed runtime/test
  files pass Ruff lint/format. Global Ruff still fails: **1,723 findings (1,592 E501)**;
  global formatting: **85 files need formatting / 366 already formatted**. `git diff --check`
  passes. Runtime remains Python **3.14.6**; no Python 3.12 or clean-wheel qualification.

**Status: PARTIALLY COMPLETE — Phase 3.** Durable observed risk memory and physical gate
receipts are implemented for the opt-in dispatcher, with read-only reconstruction. This is
not a continuous market peak, complete decision provenance or independent time attestation.
Clock provisioning, coherent rollback of every trusted root/receipt, full feature/source/
candidate/risk/sizing/veto trace, account/root mapping, capacity/throughput qualification,
external process-stall supervision and operating qualification remain open. Used-session
reopening stays blocked; no operating lane or paid service is qualified.

Next experiment: bind captured-history feature/source availability to bounded complete
candidate/risk/sizing/no-trade traces in fresh synthetic sessions. Stop if late/revised inputs
change committed decisions, veto evidence disappears, replay creates execution effects, or
incomplete provenance grants permission. Keep reopening and external qualification gated.

Delivery: `/tmp/netos-remediation-3340be0-risk-memory-20261203.zip`, root-relative cumulative
delta against the untagged HEAD above, retaining all prior delta source members. Manifest
records baseline, exact inclusion and per-file hashes; `DELETIONS.txt` remains empty. Verify
CRC, safe paths and exact current file bytes. Adjacent `.zip.sha256` records the archive
digest. API, provisioning change, bounds and trust limits: `paper-risk-memory.md`.

## 3 December 2026 — Phase 3 bounded sampled dispatch and independent STOP heartbeat (F01/F16/F04)

Started/finished at unchanged HEAD `3340be0d1ffd4cf8eaac47c2b931ffd8bc355c97`.
Preserved all earlier dirty/untracked work and historical review inputs. Changes remain
uncommitted; checks cover this working tree, not a clean checkout or installed wheel.
No commit/push, provider, credential, deployment, release or actual operator-session
operation was performed. No real key/grant was installed.

**Established omission.** Fresh composition required a stable injected time sample and an
external caller to deliver STOP/expiry heartbeats. No dispatcher fenced slow/late strategy
or control work. Initial new acceptance collection failed on the missing dispatcher module;
used-session reopening stayed blocked.

**Implemented.** ADR-48 adds opt-in PaperDispatcher over externally provisioned unused root/
identity, actual configured components and signed authority. One dedicated worker acquires,
uses and closes the unchanged thread/fork-bound lease. Queue capacity is one; concurrent
caller requests are refused. All mutations/queries run on that owner. A separate watchdog
only probes current controls/configuration/time and sets a sticky fence. It never borrows
the lease. Explicit positive action/heartbeat bounds are required, interval below timeout,
within platform wait capacity; no financial limit or operating interval was selected.

Use a fixed logical sample for the existing broker/feed contract and fresh UTC/monotonic
reads before permission/effects. Reject invalid/regressing clocks, missed heartbeat and
expired active-action budgets. Regular pulses never renew the action deadline. A bounded
real caller wait also fences frozen-injected-time stalls. Recheck the fence, budget and
copied current grant window after control/source I/O, before/after durable INTENT and before
each fill booking. Revalidate actual-time bar/quote/book eligibility at submission/booking.
Allow a trusted feature factory to build snapshots for the owner's exact sampled timestamp.
Keep the existing risk/sizing/current-authority/consumed-liquidity/settlement path intact.

Independent heartbeat reads current STOP/revocation/expiry without market events. The owner
uses a read-only exact Decimal TTL-due query and writes heartbeat evidence only when due;
normal no-op pulses conserve broker/settlement/feed histories. On fencing, only the owner
cancels known pending orders and confirms terminal outcomes. An active/stalled writer defers
that confirmation. Unresolved or poisoned histories keep cancellation unconfirmed with an
error diagnostic. Close cannot steal a stalled owner's lease; no reset, forced thread kill,
used-root adoption or execution reopening is introduced.

**Reproduced during verification.** A first worker-per-action attempt failed the existing
owning-thread lease check; the dedicated owner now acquires the lease itself without changing
that rule. An advancing-UTC test exposed physical watchdog checks moving the same authority
clock ahead of the owner's logical sample, which then correctly refused a backwards clock.
Separate read-only authority clock views now retain identical roots/keys/grants/hashes/
minimum receipts while enforcing monotonicity within each clock domain. No signature,
anchor, grant scope or clock-regression check was relaxed. Slow control/intent/cost and stale
physical-time data acceptance cases exercise final-effect checks and incomplete-evidence
refusal, rather than equating a timeout with zero effects or completed cancellation.

Verification (synthetic/offline, temporary TEST-ONLY keys/data):

- `.venv/bin/python -m pytest -q`: **1,955 passed + 115 subtests**, **141.87 seconds**.
  `.venv/bin/python -m pytest -q tests/remediation`: **648 passed**, **50.79 seconds**.
  Focused dispatcher/fresh-session/startup/feed/reservation/settlement/journal/authority/
  ownership files: **347 passed**, **49.08 seconds**. New dispatcher module alone:
  **31 passed**, **12.63 seconds**. Full/focused runs retain existing fresh-process and
  SIGKILL component recovery boundaries; no new operating-session/power-loss qualification.
- Actual sampled strategy/risk/sizing/fill and duplicate-liquidity conservation; advancing
  UTC feature factory; idle STOP/revocation/expiry; strict TTL without a matching quote;
  no-op journal conservation; stalled strategy and control read; real caller timeout with
  frozen injected time; active budget despite regular pulses; missed heartbeat; bad/regressed
  clocks; control read and artifact failures; expiry after slow probe/intent/cost; actual-time
  feed staleness before submission and booking; cancellation failure/unconfirmed effects;
  concurrent callers; owner-only access; close while stalled and used-root restart refusal.
- Import checker **0 violations**. `mypy domain shared`: **46 files passed**. Scoped
  `mypy --follow-imports=silent` on paper_dispatcher/fresh_paper_session/paper_settlement/
  durable_paper/startup_authority: **5 files passed**. Established three Node suites:
  **43 passed**, no failures/skips. Six changed runtime/test files pass Ruff lint/format.
- Global Ruff still fails: **1,723 findings (1,592 E501)**. Global format still fails:
  **85 files / 363 already formatted**. `git diff --check` passes. Python **3.14.6**.
  Broader typing/package/mechanical debt remains open. No Python 3.12, clean-wheel, real
  provider/session, real power-loss or distributed-filesystem qualification was performed.
  No financial numeric/fee policy, historical result or import rule was weakened.

**Status: PARTIALLY COMPLETE — Phase 3.** The bounded sampled-clock driver/independent
heartbeat is implemented as an opt-in component. Timing bounds/clocks are still trusted
bootstrap inputs; their signed/attested provisioning and complete durable physical-time
receipts remain open. Logical event stamps do not independently prove actual dispatch time.
Python cannot preempt blocked filesystem/critical primitives safely; an effect already
underway can remain uncertain, and a stalled owner can retain its lease. No hard real-time
stop latency or completed cleanup is implied. Complete durable observed risk/decision memory,
full feature/source composition, coherent rollback, account/root mapping, capacity/throughput,
external process/operator stall supervision, used-session reopening and operating qualification
remain open. No operating lane or paid service is qualified.

Next experiment: persist/reconstruct observed peak/latch/rate and physical dispatch-policy/
window receipts in a bounded read-only recovery contract. Keep used-session reopening blocked.
Stop if recovered memory lowers risk constraints, a late/fenced action permits new risk,
replay duplicates effects or incomplete evidence produces execution permission. This bounded
slice ends here; the next needs its own acceptance checks and evidence record.

Delivery: `/tmp/netos-remediation-3340be0-dispatcher-20261203.zip`, a root-relative cumulative
delta against the exact untagged commit above, retaining previous support and historical
inputs. Manifest records baseline/per-file hashes; `DELETIONS.txt` is empty. Includes **52
source files**. Verify CRC, safe paths, every prior delta source member and exact current
file hashes/bytes. Adjacent `.zip.sha256` records the archive digest. Design/API/time limits:
`paper-dispatcher.md`.

## 2 December 2026 — Phase 3 fresh per-action governed paper composition (F01/F16/F08)

Started/finished at unchanged HEAD `3340be0d1ffd4cf8eaac47c2b931ffd8bc355c97`.
Preserved all earlier dirty/untracked work and historical review inputs. Changes remain
uncommitted; checks cover this working tree, not a clean checkout or installed wheel.
No commit/push, provider, credential, deployment, release or actual operator-session
operation was performed. No real key/grant was installed.

**Established omission.** ADR-46 bound actual artifacts and checked read-only recovery, but
there was no fresh per-action composition invoking the strategy and actual risk/sizing.
Lower component APIs could accept caller approvals/requests. Initial new acceptance
collection failed on the missing fresh-session module; used-session reopening stayed blocked.

**Implemented.** ADR-47 adds opt-in FreshPaperSession over actual bound components and an
already acquired unused lease. Check current signed permission/configuration before creating
settlement/feed evidence and before every action. Call the actual strategy internally,
outside the shared control lock; recheck STOP/expiry/configuration afterwards, for each
candidate, after sizing and even after zero-candidate cycles. Hold the existing ledger lease
and shared control lock across bounded final actions. Existing broker checks remain intact.

Derive the universe from current signed instruments. Require exact unique current snapshot/
universe bindings and strategy attribution. Caller feature snapshots remain trusted; this
is not a full capture-to-feature availability proof. Build risk inputs from reconciled ledger,
current eligible captured marks and whole-book pending BUY/SELL reservations. Track observed
peak equity, latched drawdown and rolling accepted submission attempts without public caller
resets. Apply actual RiskEngine checks before size_order; cap its approved ceiling by signed
operator quantity and record control evidence. Only the sizer constructs submitted requests.
Before quote execution validate pending scope/exposure and block pending BUY fills after a
drawdown breach. Replay uses the existing consumed-liquidity and durable settlement path.

Reject concurrent/reentrant action attempts. Latch wrapper failure on action exceptions;
retain explicit safety-only heartbeat/cancellation/inspection. STOP/expiry heartbeat can
cancel resting orders without permitting fills. No autonomous STOP watcher was added.
Preserve broker/settlement/feed durability, all existing financial numeric/fee conventions
and historical artifacts. Used-lease acquisition and component constructors still refuse
restart; no reset, adoption, permission writer or reopening capability was introduced.

**Time and trust limits.** The existing API uses a stable sampled UTC processing clock,
including exact agreement with the broker clock. A changed decision sample refuses the
cycle. This is injected logical-clock composition evidence, not a datetime.now-based driver
or real-time permission lease. A bounded dispatcher must refresh trusted time at dispatch,
handle slow/stalled actions and drive STOP/expiry heartbeats without waiting for feed traffic.
Peak/latch/rate/previous-universe memory is not a durable restart contract; reopening stays
blocked. No complete durable feature/veto/no-trade decision trace, provider qualification,
source/bytecode/process attestation or OS/credential isolation was established.

Verification (synthetic/offline, temporary TEST-ONLY keys/data):

- `.venv/bin/python -m pytest -q`: **1,924 passed + 115 subtests**, **128.52 seconds**.
  `.venv/bin/python -m pytest -q tests/remediation`: **617 passed**, **37.32 seconds**.
  Focused fresh-session/startup/feed/reservation/settlement/journal/authority/ownership:
  **316 passed**, **35.31 seconds**. New composition module alone: **46 passed**, **5.61 seconds**.
- Actual baseline strategy → actual risk → sizing → durable submission → later eligible
  quote → lifecycle/portfolio fill; duplicate quote gives zero new fills. Actual composed
  histories reconstruct through fresh read-only startup reconciliation with reopening false.
  Existing fresh-process/SIGKILL component recovery boundaries run in focused/full suites.
- Every action checks STOP/revocation/expiry. Test changes to all six actual configuration
  inputs, STOP/configuration mutation in strategy, final mutation in sizing, empty-cycle STOP,
  clock regression/change, missing/duplicate/stale/future snapshots, wrong strategy identity,
  feed absence, candidate price substitution, pending reservations/rate, observed drawdown
  latch/rebound and blocked pending BUY fills. Test both locks during final submission,
  replacement-grant denial, cancellation after config denial, concurrency and used-lease refusal.
- Import checker **0 violations**; `mypy domain shared` **46 files passed**; scoped
  `mypy --follow-imports=silent` on fresh_paper_session/paper_feed_recovery/paper_settlement:
  **3 files passed**. Established three Node suites: **43 passed**, no failures/skips.
  Four changed runtime/test files pass Ruff lint/format. Global debt remains **1,723 findings
  (1,592 E501)** and **85 format failures / 360 formatted**. `git diff --check` passes.
  Python **3.14.6**; no Python 3.12, clean wheel, real provider/session, real power-loss or
  distributed-filesystem qualification. Broader typing and package/mechanical debt stays open.

**Status: PARTIALLY COMPLETE — Phase 3.** Fresh per-action composition is implemented as an
opt-in sampled-clock component. Trusted bootstrap/time/receipts, independent STOP/expiry
scheduling, durable complete risk/decision provenance, full feature/source composition,
coherent rollback, account/root mapping, capacity/throughput, used-session reopening and
operational qualification remain open. No operating lane or paid service is qualified.

Next experiment: a bounded sampled-clock dispatcher with independent STOP/expiry heartbeat
and fail-closed slow/stalled action handling, using an injected clock and no provider. Keep
used-session reopening blocked. Stop if cached time outlives current permission, STOP delivery
failure permits new risk, replay replenishes liquidity, effects duplicate or incomplete
evidence grants an execution capability. This bounded slice ends here; the next needs its
own acceptance checks and evidence record.

Delivery: `/tmp/netos-remediation-3340be0-composition-20261202.zip`, a root-relative cumulative
delta against the exact untagged commit above, retaining previous support and historical
inputs. Manifest records the baseline and each source hash; `DELETIONS.txt` is empty. Verify
CRC, safe paths, all prior delta source members and exact current file hashes/bytes. The
archive includes **49 source files**. Adjacent
`.zip.sha256` records the archive digest. Design/API/time contract: `fresh-paper-session.md`.

## 2 December 2026 — Phase 3 actual configuration and current-authority startup reconciliation (F01/F16/F08)

Started/finished at unchanged HEAD `3340be0d1ffd4cf8eaac47c2b931ffd8bc355c97`.
Preserved prior dirty/untracked authority, ownership, journal, settlement, reservations,
feed and F13 work plus historical review inputs. Changes remain uncommitted; checks cover
this working tree, not a clean checkout or installed wheel. No commit/push, provider,
credential, deployment, release or actual operator-session operation was performed.
No real key/grant was installed.

**Established omission.** Joint recovery reconstructed accounting, pending risk and feed
admissions but accepted caller-declared role hashes and had no current-authority startup
verdict. Initial new acceptance collection failed on the missing startup module. Used-session
reopening remained blocked. This slice implements the read-only gate, not reopening.

**Implemented.** ADR-46 derives strategy/risk/sizing/data hashes from actual configured
components and bounded local source artifacts. Add baseline strategy and real Upstox mapper
configuration descriptors; bind actual risk-rule identity, mapper fingerprint, feed quality,
supervisor and executable-quote settings. Accept no precomputed role hashes in the binder.
Canonical typed JSON rejects nonfinite inputs. Bound source reads to 2 MiB and configuration
artifacts to 128 KiB; refuse missing, symlink, FIFO, oversized and changing source artifacts.
These storage bounds select no financial numeric policy.

Assess under the exclusive ledger guard then the shared current-control lock, matching
execution lock order. Require exact role hashes/session/account binding and current signed
permission, STOP/revocation/window and anchored controls. Reconstruct all three histories
with original requests and external receipts. At completion reject clock regression,
changed artifacts and expiry. Require healthy quality/usable quote coverage; derive fresh
execution-eligible marks from replayed captured evidence. Reconstruct reservations; refuse
halts, narrower current instrument/quantity scope and pending gross/leverage/position limits.
Pending SELLs supply no proceeds or exposure credit. Preserve existing cash-before-future-fee
reservation semantics and all numeric/fee policies.

Return frozen metadata, heads, times and an evidence hash. Write no history, grant no lease,
clear no halt and keep `execution_reopen_allowed=False`. A successful verdict is a point-in-time
snapshot; it cannot authorize a later action. Source fingerprints identify local artifacts,
not loaded bytecode, transitive dependencies, trusted descriptors or OS/process attestation.
Trusted configuration objects, UTC clock, keys, roots and external receipts remain required.

**Reproduced during verification.** Typed authority denials initially inherited ValueError,
so the recovery wrapper obscured them as generic incomplete recovery. The new STOP/config
acceptance cases failed; RuntimeError-based denial types now preserve the specific denial
without weakening the recovery wrapper or exposing exception details.

Verification (unit/contract and synthetic integration, temporary TEST-ONLY keys/data):

- `.venv/bin/python -m pytest -q`: **1,878 passed + 115 subtests**, **124.07 seconds**.
  `.venv/bin/python -m pytest -q tests/remediation`: **571 passed**, **33.72 seconds**.
  Focused startup/feed/reservation/settlement/journal/authority/ownership files:
  **270 passed**, **32.26 seconds**. Startup module alone: **40 passed**, **5.60 seconds**.
  Full run includes the existing pipeline E2E and SIGKILL recovery boundaries.
- New cases: matching actual artifacts, changed strategy/risk/sizing/mapper/quality/silence,
  current STOP/revocation, expiry during replay, clock regression, mutation during replay,
  control rollback, missing/foreign history, missing original requests, stale feed, active
  halts, pending limits, narrower current scope and both ledger/control locks held in recovery.
  Two fresh inspector processes return identical evidence; a subsequent fresh process rejects
  STOP. Check no writes, immutable metadata and no ownership/reopening capability. Test all
  eight real mapper constructor configuration axes and unsafe source artifacts.
- `.venv/bin/python scripts/check_import_graph.py`: **0 violations**.
  `.venv/bin/python -m mypy domain shared`: **46 files passed**. Scoped
  `mypy --follow-imports=silent` on runtime_artifact/startup_authority/paper_startup/
  paper_feed_recovery/paper_settlement: **5 files passed**. Broader existing typing debt
  remains open. Established three frontend Node suites: **43 passed**, no failures/skips.
- Ruff lint/format passes for those five runtime modules plus the new startup test module.
  Only the added descriptor methods in the three older modules were formatted; no broad
  mechanical cleanup. Global Ruff still fails: **1,723 findings (1,592 E501)**;
  format check still fails: **85 files / 357 already formatted**. `git diff --check` passes.
  Python **3.14.6**. No Python 3.12, clean-wheel, real-session, real power-loss or distributed-
  filesystem qualification. No historical artifact or import rule was weakened.

**Status: PARTIALLY COMPLETE — Phase 3.** Actual artifact binding and current-authority
read-only startup reconciliation are implemented for this opt-in component. Fresh per-action
composition, complete fresh-order RiskContext (including drawdown/latch/rate/universe/promotion
inputs), used-session reopening policy, trusted provisioning, coherent rollback, account/root
mapping, stop-delivery failure handling, scheduling, capacity/throughput and complete runner
qualification remain open. No operating lane or paid service is qualified.

Next experiment: compose a fresh governed session from these bound components and prove
per-action current-authority/configuration/risk/sizing checks through feed to settlement,
while used-session reopening stays blocked. Stop if changed configuration/current STOP
permits new risk, replay replenishes liquidity, approval/fill effects duplicate or incomplete
evidence produces an execution capability. This bounded slice ends here; the next slice needs
its own acceptance checks and evidence record.

Delivery: `/tmp/netos-remediation-3340be0-startup-20261202.zip`, a root-relative cumulative delta
against the exact untagged commit above, including earlier untracked support and historical
review inputs. Manifest records baseline and per-file hashes; `DELETIONS.txt` is empty.
Archive includes **46 source files**; verified CRC, safe root-relative paths, exact full-delta
inclusion and every source hash/current file byte match. The adjacent `.zip.sha256` records
the archive digest. This checkout has no baseline tag. Design/API/trust limits:
`paper-startup-reconciliation.md`.

## 2 December 2026 — Phase 3 durable feed-state/consumed-event reconstruction (F01/F16/F06)

Started/finished at unchanged HEAD `3340be0d1ffd4cf8eaac47c2b931ffd8bc355c97`.
Preserved prior dirty/untracked authority, ownership, journal, settlement, reservation and
F13 work plus historical review inputs. Changes remain uncommitted; checks cover this
working tree, not a clean checkout or installed wheel. No commit/push, provider, credential,
deployment, release or actual operator-session operation was performed. No real key/grant
was installed.

**Established omission.** Joint accounting/pending-risk recovery retained broker replay
guards without a feed quality/transport/quote-coverage reconstruction or exact tick-admission
contract. Initial new acceptance collection failed on the missing feed-recovery module;
the conservative restart block remained intact. This slice implements that component.

**Implemented.** ADR-45 adds opt-in India/INR `PaperFeedCoordinator` around a new settlement
coordinator, mapper and fresh quality/supervisor/pipeline instances. Bind actual quality,
supervisor and execution-quote policies plus declared mapper type/provider/fingerprint.
Mark ownership DIRTY before even feed-only evidence changes. Fsync typed raw input INTENT
before mapping/assessment/execution and EFFECT before returning success. Include exact
results, feed pre/post-state hashes, processing time and broker/settlement heads. Preserve
quality identities/revisions/counts/feed gaps, transport events/sticky failures and quote
coverage. Bind mapped quotes to exact frame hash/source/provider. Never infer book age
from receipt freshness or promote a bar to an execution quote.

Eligible canonical quotes pass the existing executable-book policy and signed durable
broker/settlement path. Blocked feed eligibility never calls the broker; current STOP may
still yield a recorded HALT even when market data is eligible. Readiness is not permission.
Retain broker consumed content identities, packet aliases, book-time guards and counters.
Bound feed storage to 16 MiB / 512 records (256 operations) / 1 MiB per record/header, with
intent/effect capacity reserved before action. Require atomic replacement and directory
fsync; observe history/state before each step and poison on failure/outside mutations.
No reset, pruning, rollover, used-stream adoption or permission writer is introduced.

Joint inspection holds one exclusive guard across fresh broker, lifecycle/portfolio and
feed reconstruction. Require three external receipts and original sizing requests. Compare
every mapper/quality/state result and monotonic cross-history anchor. Each eligible feed
execution must span one exact matching broker TICK/time/fill or denial HALT; every broker
TICK must have feed evidence. Refuse incomplete intents, foreign/regressed anchors, changed
configuration/mapping and missing tick admissions. Return copied feed/replay diagnostics
and the read-only accounting view, preserving pending risk and halts. Write no evidence,
grant no lease and keep `execution_reopen_allowed=False`. Accounting inspection remains
available separately when incomplete feed evidence refuses feed reconstruction.

**Reproduced during new-component verification.** A rehashed result substituting JSON
`false` for expected `0` passed ordinary Python equality. A new regression failed as
expected; canonical typed configuration/result hashes now reject the substitution.
Header capacity is enforced on reads as well as initialization. This was corrected before
the final runs below; the earlier full pass preceded the additional regression/fix.

Verification (unit/contract and synthetic integration, temporary TEST-ONLY keys):

- Final `.venv/bin/python -m pytest -q`: **1,838 passed + 115 subtests**, **135.55 seconds**.
  Final remediation suite: **531 passed**, **31.53 seconds**. Focused feed/reservation/
  settlement/journal/authority/ownership: **230 passed**, **30.29 seconds**. New feed
  module alone: **43 passed**, **8.58 seconds**. Full run includes existing pipeline E2E.
- Five actual SIGKILL boundaries: after quality effect, mapped-frame effect, executable
  intent, broker fill and feed execution effect. Two separate fresh inspector processes
  per boundary reconstruct complete histories consistently or refuse uncertainty while
  keeping accounting inspectable and normal ownership blocked. Check exact pending cash,
  consumed approval use and duplicate packet diagnostics. Existing six settlement crash
  boundaries also run in the focused/full suites.
- Test duplicate/revised/late/invalid/nonfinite bars; disconnect/reconnect/sticky failure;
  book versus receipt age; partial-fill STOP; duplicate/conflicting packet delivery; exact
  raw-frame association; actual replay configuration/mapper changes; malformed/missing/
  duplicate-field/symlink/FIFO/oversized storage; rehashed semantic/type mismatches; live
  and anchored rollback; outside TICKs; before/after replacement failures; mandatory
  directory fsync; capacity, clock boundaries and feed-only used-state restart refusal.
- Import checker **0 violations**; `mypy domain shared` **45 files passed**. Scoped
  `mypy --follow-imports=silent` on the four changed runtime modules **passed**; broader
  existing typing debt remains open. Established frontend suites: **43 passed**, no
  failures/skips. Five changed runtime/test files pass Ruff lint/format. Global debt:
  **1,723 findings (1,592 E501)** and **85 format failures / 352 formatted**.
  `git diff --check` passes. Python **3.14.6**.
- No Python 3.12, clean-wheel, real-session, real power-loss or distributed-filesystem
  qualification. No numeric/fee policy, historical artifact or import rule was weakened.

**Status: PARTIALLY COMPLETE — Phase 3.** Fresh feed/accounting/pending-risk inspection is
implemented for this opt-in component. Actual strategy/risk/sizing/data artifact-to-signed-
hash derivation, a current-authority startup/reconciliation gate and session reopening are
still open. A caller-declared mapper fingerprint/clock is not independent artifact/time
provenance. Trusted receipts/root/key/clock provisioning, coherent rollback, account/root
mapping, stop-delivery failure handling, scheduling, storage throughput/capacity and complete
runner qualification remain open. No operating lane or paid service is qualified.

Next experiment: bind actual configuration artifacts to the signed authority and evaluate
an explicit startup/reconciliation verdict against current STOP/expiry/revocation and all
three recovered histories. Keep reopening blocked while defining that gate. Stop if changed
configuration/current STOP permits new risk, replayed packets replenish liquidity, an
approval/fill applies twice or incomplete recovery yields an execution capability. This
slice ends here; the next slice needs its own acceptance checks and evidence record.

Delivery: `/tmp/netos-remediation-3340be0-feed-20261202.zip`, a root-relative cumulative delta
against the exact untagged commit above, including earlier untracked support and historical
review inputs. Manifest records baseline and per-file hashes; `DELETIONS.txt` is empty.
This checkout has no baseline tag. Design/API/trust limits: `paper-feed-recovery.md`.

## 2 December 2026 — Phase 3 pending-risk reconstruction (F01/F16/F08)

Started/finished at unchanged HEAD `3340be0d1ffd4cf8eaac47c2b931ffd8bc355c97`.
Preserved prior uncommitted/untracked authority, ownership, journal, settlement and F13
work plus historical review inputs. Checks cover this working tree, not a clean checkout
or installed wheel. No commit/push, provider, credential, deployment, release or actual
operator-session operation was performed. No real key/grant was installed.

**Established omission.** Joint financial recovery exposed no reconstructed pending-risk
inputs for the risk engine or whole-book sizer. Initial new acceptance collection failed
on the missing reservation module; the existing restart block remained intact. This slice
closes the pending-order portion of the previous next experiment. Feed-state recovery is
explicitly deferred to the following bounded slice.

**Implemented.** ADR-44 adds read-only `pending_reservations(...)` to the live settlement
coordinator and recovered view. Derive remaining whole-share quantities from original
requests, restored lifecycle fills and independently replayed broker statuses. Validate
unique consumed approvals, exact request/order bindings, confirmed states and complete
total/filled/remainder evidence. Preserve both journal heads and active halts. Reserve BUY
cash/exposure across the whole book; SELL encumbers settled shares, supplies no unfilled
proceeds and never nets BUY exposure. Cancel requests alone release nothing; confirmed
terminal/absent outcomes may release their remainder.

Require explicit positive finite Decimal marks, nonempty evidence IDs, aware UTC times
and an explicit positive maximum age. Refuse missing/stale/future marks, over-encumbered
shares and BUY notional above reconciled cash. Frozen results and copied sizing fields
support the existing RiskContext/SizingInputs contracts. Use existing durable histories;
add no independent mutable reservation ledger, write no checkpoint, clear no halt, issue
no approval and keep `execution_reopen_allowed=False`. Live queries refuse outside broker
changes; offline queries reflect the anchored joint-inspection snapshot. Mark failure
does not poison valid accounting. See `paper-pending-reservations.md` for semantics/limits.

Verification (unit/contract and synthetic integration, temporary TEST-ONLY keys):

- `.venv/bin/python -m pytest -q`: **1,795 passed + 115 subtests**, **124.31 seconds**;
  full run passed. `.venv/bin/python -m pytest -q tests/remediation`: **488 passed**,
  **27.13 seconds**. Focused reservation/settlement: **75 passed**, **8.35 seconds**,
  including **31 new reservation cases** and **44 existing settlement cases**.
- Extend six real SIGKILL boundaries (approval intent, broker acceptance/fill, lifecycle
  fill, portfolio checkpoint, application receipt): two separate fresh inspector processes
  per boundary reconstruct exact pending quantities/notional, retain recovery halts and
  keep ordinary ownership blocked. Test partial BUY/opposite SELL, multiple instruments,
  cancel request/confirmed cancellation/STOP, freshness and invalid mark boundaries,
  price-driven cash shortfall, inconsistent evidence, immutable queries and outside
  broker changes. Restored inputs exercise the actual risk engine and sizer: removing a
  BUY reservation changes the synthetic risk verdict and available cash quantity.
- Import checker **0 violations**; `mypy domain shared` **45 files passed**; scoped
  `mypy --follow-imports=silent` on the two changed runtime modules **passed**.
  Existing broader typing debt remains open. Established frontend suites: **43 passed**,
  no failures/skips. Four changed runtime/test files pass Ruff lint and format checks.
  Global Ruff debt remains **1,723 findings (1,592 E501)**; format **85 need changes /
  347 formatted**. `git diff --check` passes. Python **3.14.6**.
- No Python 3.12, clean-wheel, real-session, real power-loss or distributed-filesystem
  qualification. Marks remain externally supplied valuation evidence; timestamp/ID
  validation does not independently prove provider validity, execution price or feed
  readiness. Reservation cash is before future fees, matching existing sizing policy.

**Status: PARTIALLY COMPLETE — Phase 3.** Pending-reservation reconstruction is implemented;
feed-quality/transport/consumed-event recovery, actual risk/sizing/feed config derivation
and a current-authority reopening gate remain open. A successful accounting/reservation
query is not current permission. Trusted receipts/key/clock/root provisioning, coherent
rollback, account/root mapping, stop-delivery failure handling, scheduling and complete
operational runner qualification remain open. No operating lane or paid service is qualified.

Next experiment: persist/reconstruct feed-quality, transport and consumed-event identities
with fresh instances, then reconcile them with broker replay guards and pending risk before
designing reopening. Stop if replayed packets replenish liquidity, a pending BUY loses its
reservation, a fill/approval applies twice, or incomplete feed evidence/current STOP permits
new risk. This slice ends here; the next slice requires its own checks and evidence record.

Delivery: `/tmp/netos-remediation-3340be0-pending-20261202.zip`, a root-relative cumulative
delta against the exact untagged commit above, including earlier untracked support and
historical review inputs. Manifest records baseline and per-file hashes; `DELETIONS.txt`
is empty. This checkout has no baseline tag.

## 2 December 2026 — Phase 3 joint lifecycle/portfolio reconstruction (F01/F16)

Started/finished at unchanged HEAD `3340be0d1ffd4cf8eaac47c2b931ffd8bc355c97`.
Preserved prior authority/ownership/journal/F13 work, untracked dependencies and historical
inputs. Changes remain uncommitted; checks cover the working tree, not a clean checkout or
installed wheel. No commit/push, provider, credential, deployment, release or actual operator
session operation was performed. No real key/grant was installed.

**Established omission.** Broker replay existed without a joint approval/lifecycle/
portfolio reconstruction contract. Existing settlement tests retained the broker in memory.
Initial new acceptance collection failed on missing `simulation.paper_settlement`; this
was a component omission, not a bypass of the existing restart block.

**Implemented.** `PaperSettlementCoordinator` (ADR-43) accepts a new unused durable broker,
explicit expected risk-rule version and clock. Original requests and RiskDecision objects
pass existing lifecycle approval checks; approval/key intent commits before the broker call.
Persist lifecycle and portfolio snapshots together, hash-linked to the exact broker head
and risk-rule version. Portfolio candidate financials and fill ledger commit before live
adoption, so a lifecycle application receipt may legitimately lag. Require atomic replacement,
file fsync and mandatory directory fsync; failure poisons the coordinator. Refuse existing
state or outside broker mutations rather than silently adopting them live. Bound storage
to 16 MiB / 512 state records / 1 MiB record; no pruning/reset/repair/rollover.

Joint inspection holds one exclusive guard across both histories, requires external broker/
settlement head receipts and original sizing requests, then restores fresh broker/lifecycle/
portfolio instances. Validate canonical snapshots, consumed approval bindings, exact requests,
fill identities and all six fee components, portfolio execution-order prefixes and backed
application receipts. Look up uncertain submissions and replay evidence without resending;
settle missing effects exactly once, preserving halts and refusing still-unresolved state.
Finally compare cash, positions, cost basis and lifecycle state/quantity against the broker.
Return copied read queries; write no source evidence, clear no halt, grant no lease and keep
`execution_reopen_allowed=False`. See `paper-settlement-recovery.md` for APIs and limits.

The standard broker fill query groups by order. New `execution_fills()` preserves actual
buy/sell chronology, avoiding changed cost basis/realized P&L during settlement. Raw query
semantics, numeric/fee/risk policies, calculators and historical artifacts remain intact.
The leaf has no governance import or permission writer. An initial import check found one
forbidden hash-helper dependency; strict local JSON encoding and shared hashing removed it
without changing architecture rules.

Verification (offline/synthetic, temporary TEST-ONLY keys):

- `.venv/bin/python -m pytest -q`: **1,764 passed + 115 subtests**, **111.10 seconds**;
  full run passed. `.venv/bin/python -m pytest -q tests/remediation`: **457 passed**,
  **18.95 seconds**. Focused settlement/journal/authority/ownership: **156 passed**,
  **14.31 seconds**, including **44 new settlement cases**.
- Actual processes are SIGKILLed after approval intent, broker acceptance, broker fill,
  lifecycle fill checkpoint, portfolio checkpoint and application receipt. Separate fresh
  processes reconstruct each boundary twice, preserve approval use and keep restart blocked.
  Other tests cover partial-fill STOP, approval reuse, chronological cost basis, foreign
  orders/economics, missing originals/wrong risk version, query isolation, unchanged source
  evidence, live/anchored rollback, malformed/symlink/FIFO/oversized storage, rehashed semantic
  mismatches, capacity, pre/post-replacement failures and mandatory directory-fsync failure.
- Import checker **0 violations**; `mypy domain shared` **45 files passed**. Scoped
  `mypy --follow-imports=silent` on `simulation/paper_settlement.py` and the durable adapter:
  **2 changed runtime modules passed**. Existing broader typing debt remains open.
  Established frontend Node suites: **43 passed**, no failures/skips.
- Three changed runtime/test files pass Ruff lint/format. Global debt: **1,723 findings
  (1,592 E501)**; format **85 need changes / 344 formatted**. `git diff --check` passes.
  Python **3.14.6**. No Python 3.12, clean-wheel, real-session, real power-loss or
  distributed-filesystem qualification.

**Status: PARTIALLY COMPLETE — Phase 3.** Joint accounting reconstruction is implemented;
session resumption and a complete governed runner are not. Actual risk/sizing/feed config
derivation, feed-quality/event-state recovery and pending-risk reconciliation remain open.
Historical approvals/receipts are not current permission. Trusted head/key/clock/root
provisioning, account/root mapping, stop-delivery failure handling, scheduling and production
capacity remain open. Stale external receipts plus coherent rollback remain undetectable.
Exhaustion/failure blocks cleanup mutations too. No operating lane or paid service is qualified.

Next experiment: persist/reconstruct feed-quality and consumed-event identities, and rebuild
pending exposure from restored lifecycle orders. Reconcile those before designing an explicit
current-authority reopening gate. Stop if quotes replenish replayed liquidity, pending buys
lose reservations, an approval/fill applies twice, or incomplete recovery/current STOP permits
new risk.

Delivery: `/tmp/netos-remediation-3340be0-settlement-20261202.zip`, a root-relative cumulative
delta against the exact untagged commit above, including prior untracked support and historical
review inputs. Manifest records baseline and per-file hashes; `DELETIONS.txt` is empty.
This checkout has no baseline tag.

## 2 December 2026 — Phase 3 durable paper actions and offline reconstruction (F01/F16)

Started/finished at unchanged HEAD `3340be0d1ffd4cf8eaac47c2b931ffd8bc355c97`.
Prior authority/ownership/F13 work, untracked dependencies and historical audit inputs
are preserved. Changes remain uncommitted; verification covers this working tree.
No commit/push, provider, credential, deployment, release or actual operator-session
operation was performed. No real key/grant was installed.

**Established omission.** The restart marker correctly blocked potentially used sessions,
but no broker execution journal/reconstruction contract existed. Initial acceptance
collection failed on missing `durable_paper`; this was a missing component, not a newly
reproduced bypass. The first combined run then found one missing recovery-view identity
attribute, which was fixed before the expanded acceptance and full runs below.

**Implemented.** Opt-in `DurablePaperBroker` (ADR-42) composes existing signed controls
and exclusive ownership with an execution-step hook. Fsync hash-linked INTENT before
each outer placement/retry, tick, heartbeat, cancellation or denial cleanup; fsync EFFECT
before acknowledging success. Record exact typed inputs/results, pre/post broker state,
actual config identity, authority receipts and accumulated order/fill admission evidence.
Nested clock/cancel calls share the outer action. The durable config binds
`durable-governed-paper-v1` and `paper-intent-effect-journal-v1`; old in-memory grants do
not silently authorize it. Raw simulators and `GovernedPaperBroker` remain distinct
in-memory components. Their numeric/fee/quote policies and historical artifacts are intact.

Journal initialization takes the canonical ledger lock, requires FRESH and no existing
stream. Execution construction cannot repair missing or adopt used evidence. Bound reads
and writes (16 MiB / 2,048 records / 1 MiB record), reserve effect capacity, check exact
observed history, and require atomic replacement/file fsync/mandatory directory fsync.
No pruning/reset/repair exists. Failed actions or writes poison future mutations.
`ExecutionDurabilityError` does not claim no order exists; post-action failure preserves
uncertain outcomes and readable reports. Undeclared fault mutation hooks are disabled.

`inspect_paper_recovery` excludes live owners, requires an external journal-head receipt,
and rejects broken identity/chain, required-head rollback and unmatched intents. Replay
complete pairs into a new raw engine, compare every result/state and derived admission
set, then reconcile ledger accounting from fills. Exact state includes order bindings,
acceptance time, lifecycle transitions, cumulative costs, quote replay guards and book
clocks. Return only copied read queries and a state hash. It does not reset ownership,
return an execution capability or authorize restarting. See `paper-execution-journal.md`.

Verification (offline, synthetic ledgers and TEST-ONLY keys):

- `.venv/bin/python -m pytest -q`: **1,720 passed + 115 subtests**, **109.15 seconds**;
  the full run passed. `.venv/bin/python -m pytest -q tests/remediation`: **413 passed**.
  Focused journal/authority/ownership suite: **112 passed**, **11.62 seconds**, including
  **39 new journal cases**, existing 45 authority cases and 28 ownership cases.
- Real child processes are SIGKILLed before intent persistence, after intent, after state
  mutation and after effect persistence; a separate fresh inspector reconstructs complete
  evidence or refuses uncertain state. All four leave ordinary execution restart blocked.
  Checks also cover stop after a partial fill, cancellation/expiry, exact retry/conflict,
  duplicate quotes, cumulative intraday brokerage cap, active-owner exclusion, config
  mismatch, missing/corrupt/oversized/duplicate/symlink/FIFO evidence, anchored tail rollback,
  rehashed impossible effects, record/byte exhaustion, pre/post-replace write failures,
  mandatory directory-fsync failure and unserializable post-action effects.
- Import checker: **0 violations**. `mypy domain shared`: **45 files passed**.
  `mypy --follow-imports=silent` on authority, ownership, governed/durable adapters and
  journal: **5 runtime files passed**. This scoped check does not close the previously
  reported seven existing errors in unchanged dependencies. Frontend Node suites:
  **43 passed**, no failures/skips.
- Five runtime/test files changed in this batch pass Ruff lint/format. Global debt remains
  **1,723 Ruff findings (1,592 E501)** and **85 files needing formatting / 342 formatted**.
  `git diff --check` passes. Python **3.14.6**. No Python 3.12, clean-wheel, real-session,
  real power-loss or distributed-filesystem qualification was performed.

**Status: PARTIALLY COMPLETE — Phase 3.** This completes durable broker-action evidence
and read-only reconstruction, not joint lifecycle/portfolio/feed recovery or reopening.
Historical admission receipts are reconstructed from recorded runtime permits; inspection
does not independently reverify their past signatures or grant current permission.
Coherent rollback with a stale external receipt remains undetectable. Trusted root/key/
clock/head provisioning, global account/root mapping, stop-delivery failure handling,
independent scheduling and full runtime composition remain open. Capacity/failure blocks
cleanup mutations too, while reports stay readable. No operational lane or paid service
is qualified.

Next experiment: fresh-process lifecycle/approval and portfolio/settlement reconstruction
against these broker reports, including a crash between broker fill and portfolio booking.
Then reconcile pending risk and feed-quality/event identities before any reopening path.
Stop if a fill/quote replay duplicates a financial effect, an approval can be consumed
again, or incomplete/mismatched recovery evidence permits new risk.

Delivery: `/tmp/netos-remediation-3340be0-journal-20261202.zip`, a root-relative cumulative
working-tree delta against the exact untagged commit above. Includes prior untracked
authority/ownership/F13 support and historical review inputs. `DELETIONS.txt` is empty;
manifest records baseline and per-file hashes. No baseline tag exists in this checkout.

## 1 December 2026 — Phase 3 exclusive session ownership and restart refusal (F01/F16)

Started and finished at HEAD `3340be0d1ffd4cf8eaac47c2b931ffd8bc355c97`.
Preserved prior authority/F13 work and historical audit inputs, including untracked
runtime dependencies. Changes remain uncommitted. No commit/push, provider, credential,
deployment, release or actual operator-session operation was performed. Verification
covers this working tree, not a clean HEAD or installed wheel.

**Reproduced.** Two governed brokers could submit under the same valid signed session.
A fresh empty broker could also submit after another instance's partial fill. Both
initial public-boundary regressions failed before the ownership gate was implemented.
The second initial case used another instance; expanded tests now cover actual process
death and fresh-process refusal, including death after a partial fill.

**Implemented.** `PaperSessionLease` (ADR-41) holds a nonblocking exclusive POSIX lock
for the owner's lifetime in one operator-configured canonical ledger root. One matching
broker/process/execution thread may bind a lease. Directory aliases cannot evade that
root's lock. Forked children cannot execute or unlock the parent's ownership; another
thread cannot execute or close it. Released/missing/mismatched leases deny broker action.

Explicit initialization creates `FRESH` evidence only when none exists. Acquisition never
initializes or repairs storage; it durably writes `OPEN`. Before any possible broker
mutation, including quote consumption, time advancement, cancellation and rejected/retry
attempts, write `DIRTY` using atomic replacement and mandatory directory fsync. A write
failure poisons ownership before action. Each admission checks marker identity/content,
revision and lock/root inode. Bound reads reject corrupt/duplicate/symlink/nonregular
markers. A used orderly close writes `RECOVERY_REQUIRED`; only an unused orderly owner
may return to `FRESH`. Crash releases the lock but preserves the recovery barrier.
There is no reset/recovery API that can silently bless an empty broker.

The governed model is now `signed-private-paper-session-v2`, binding
`exclusive-paper-session-v1` into configuration/assumptions identity. Old v1 grants do
not silently authorize v2. Existing fee/risk/quote/expiry numeric policies, raw research
adapters and historical artifacts remain unchanged. Authority unit tests intentionally
use separate synthetic ledger roots; ownership tests share a canonical root. Construction
without a lease remains possible for inspection, but grants no action permission.
See `paper-session-ownership.md` for APIs, state transitions and trust limits.

Verification (offline, synthetic ledgers and TEST-ONLY signing keys):

- `.venv/bin/python -m pytest -q`: **1,681 passed + 115 subtests**, **105.72 seconds**;
  the full run passed. `.venv/bin/python -m pytest -q tests/remediation`: **374 passed**,
  **7.90 seconds**. Focused ownership/authority tests: **73 passed**, including **28 new
  ownership cases** and the existing 45 authority cases.
- Real subprocesses test concurrent valid-grant refusal and SIGKILL both before an action
  and after a partial fill. A real fork tests inherited-capability refusal without unlocking
  the parent. Additional checks cover threads, clean unused release, used close, new grant
  over dirty state, identity mismatch, missing/corrupt/rolled-back markers, file replacement,
  symlink/FIFO rejection, disk-write failure and mandatory directory-fsync failure.
- Import checker: **0 violations**. `mypy domain shared`: **45 files passed**.
  `mypy --follow-imports=silent` on authority, ownership and governed adapter: **3 files
  passed**. This is scoped typing; the prior unrestricted extended check's seven existing
  dependency errors remain open. Established frontend Node suites: **43 passed**.
- The four ownership/authority runtime/test files changed in this batch pass Ruff
  lint/format. Global Ruff remains **1,723 findings (1,592 E501)**; global format check
  remains **85 need changes / 338 formatted**. `git diff --check` passes.
  Python **3.14.6**; no Python 3.12, clean-wheel, real-provider/session, real power-loss
  or distributed-filesystem qualification.

**Status: PARTIALLY COMPLETE — Phase 3.** This implements ownership per trusted configured
root and conservative restart refusal, not broker/portfolio/feed reconstruction. A global
account-to-ledger registry, OS isolation and protection against coherent filesystem rewrite
are not supplied. Orders, consumed quotes, fee accumulators, fills, lifecycle/portfolio
and admission evidence still need recoverable journals and reconciliation. Trusted
clock/key/control-head provisioning, failed-STOP delivery handling, independent scheduling
and complete runtime composition remain open. No operational paper lane or paid service
is qualified; no actual operator key/grant was installed.

Next experiment: durable execution-intent/effect journals and fresh-process reconstruction
and reconciliation before reopening. Preserve exact order bindings, consumed event/fill
identities and cumulative fee state across the crash boundary. Stop if a replayed fill/quote
duplicates a financial effect or missing/corrupt recovery evidence permits new risk.

Delivery: `/tmp/netos-remediation-3340be0-ownership-20261201.zip` is a root-relative
cumulative working-tree delta against the exact untagged starting commit above. It includes
earlier untracked authority/F13 runtime support and historical review inputs.
`DELETIONS.txt` is empty; the manifest identifies the baseline and per-file hashes.

## 1 December 2026 — Phase 3 signed operator authority/stop component (F01/F16)

Started at HEAD `3340be0`. Commits for prior work became visible since the previous
batch, but its commit messages do not fully describe the current contents. The earlier
F13 cost-doc edit, booking helper, F04/F13 regressions and historical review inputs were
still uncommitted/untracked and are preserved. This batch makes no commit/push, provider,
credential, deployment or release operation. Verification covers the working tree, not a
clean checkout; the untracked F13 booking helper remains necessary for tracked broker imports.

**Established omission.** Governance was still empty. The initial acceptance-test run
failed collection with a missing `governance.config.paper_authority` module. This was a
missing component, not a newly reproduced defect in the raw research adapter. Three
initial cases then passed; the expanded suite contains **45** acceptance tests.

**Implemented.** Add explicit `GovernedPaperBroker` plus read-only `PaperSessionAuthority`
(ADR-40). A supplied/pinned RSA public key verifies SHA256/PKCS#1 signed, sequenced and
hash-linked AUTHORIZE/STOP/REVOKE commands. No private key, default operator/grant/limit,
ambient clock or signing API is installed. Grants bind private INR paper mode, exact
session/authorization IDs, instruments, explicit whole-order quantity cap, config hashes
and validity. The broker hash covers its real config and actual cost schedule contents,
not just a caller-selected version string. Non-broker hashes remain composition inputs.

Every placement (including exact retry) and tick rechecks current controls and processing
clock. A preflight is available but caches no permission. Shared permission/action locks
serialize against exclusive operator appends. Observed stop/revocation/expiry/bad controls
cancel resting remainders on the next trusted-time call; queries, cancellations, original
fill settlement and reconciliation remain available. Order/fill admission records bind the
exact signed head, grant/session, key fingerprint, clock and broker hash. Failures after
acceptance retain uncertain-outcome semantics, instead of asserting that no order exists.

Operator history uses locked atomic JSON replacement; readers cannot initialize/repair
it. Bound history to 256 commands/1 MiB, with a final slot and 8 KiB reserved for stopping.
No automatic pruning/reset is allowed. Restart requires an operator-retained minimum-head
receipt; readers also remember observed heads. A fresh subprocess proves a signed stop
blocks submission, and a required stop head detects a truncated tail. Full schemas and
trust/recovery limits are in `governed-paper-authority.md`.

Verification (synthetic/offline; only temporary TEST-ONLY signing keys):

- `.venv/bin/python -m pytest -q`: **1,653 passed + 115 subtests**, 125.62 seconds;
  first full run for this batch passed.
- `.venv/bin/python -m pytest -q tests/remediation`: **346 passed**, including **45**
  authority cases. Coverage includes missing/expired/revoked/mismatched authorization,
  clock mismatch/rollback, altered signatures/history, current-head rollback detection,
  private-mode/quantity limits, changed actual fee rates, capacity reserved for a stop,
  writer/permission lock exclusion, fresh-process stop, pre-stop fill settlement exactly
  once, admission evidence and ambiguous post-acceptance I/O errors. The earlier focused
  authority/fee/expiry/idempotency/paper check passed **180 tests** before the last two
  authority cases and final admission-evidence refinements; final full-suite counts above
  cover the completed tree.
- Import checker: **0 violations**. `mypy domain shared`: **45 files passed**.
  `mypy --follow-imports=silent` on the two new runtime modules: **2 files passed**.
  An unrestricted extended mypy invocation surfaced **7 existing errors** in unchanged
  `broker/quote_policy.py` and `broker/adapters/paper_internal.py`; broader typing remains
  open. Established frontend Node suites: **43 passed**, no failures/skips.
- All three new files pass Ruff lint/format. No introduced modified-file Ruff diagnostics
  against starting HEAD. Global Ruff still fails: **1,723 findings (1,592 E501)**; global
  formatting **85 need changes / 334 formatted**. `git diff --check` passes.
  Python **3.14.6**; no Python 3.12, clean-wheel, real-provider/session or operational
  key/clock/privilege qualification.

**Status: PARTIALLY COMPLETE — Phase 3.** This is an explicit local execution boundary,
not the complete feed/strategy/risk/sizing/settlement runner. Raw research adapters retain
their original API. Shared control locks are not exclusive trading-session ownership.
Broker orders, consumed quotes, fills/fees, portfolio and admission evidence remain in
memory and are not restored by the fresh-process STOP test. A stale external head plus
coherent history rollback is not detectable. A failed STOP write raises without acknowledgment
and leaves the previous committed grant on disk; reliable stop delivery/failure handling
is still an operational gate. Private-key/OS isolation, trusted clock/head distribution,
real config derivation, independent heartbeat scheduling and full durable recovery remain open.
No operational paper session or paid service is qualified.

Next experiment: exclusive session ownership and recovery preflight. A second process
must refuse the same paper session even with a valid grant. After the owner dies, new risk
must remain blocked until durable execution/portfolio state and consumed event identities
are recovered and reconciled. Stop if both processes can place orders, unknown state permits
restart, or a replayed fill/quote duplicates a financial effect. Keep governance/stop and
settlement paths distinct during that work.

Delivery: `/tmp/netos-remediation-3340be0-authority-20261201.zip` is a root-relative
cumulative working-tree delta against exact starting commit `3340be0`. This checkout has
no baseline tag; the manifest identifies the untagged commit explicitly. It includes the
prior untracked F13 helper/tests and historical review inputs. `DELETIONS.txt` is empty.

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
