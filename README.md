# NetOS — Trading Research and Paper Testing

**Daily-loss stop (ADR-73):** Explicit signed captured ORB limits now latch daily loss,
cancel entries and request governed later-book exits, with fee-inclusive observations and
read-only reconstruction. See [contract](docs/daily-loss-stop.md) and
[verification](docs/remediation-progress.md). The selected INR 200 stop still requires
actual operator binding and a qualified feed/rehearsal before paper start.

**Paper preparation, 14 December:** Private data capture/retention/replay permission and
seven numeric paper limits are owner-confirmed. Blind candle checks and synthetic replay
pass; actual feed clocks and bound operator configuration/rehearsal remain open. See
[current progress](docs/remediation-progress.md) and [operator packet](docs/paper-first-session-rehearsal.md).
No actual paper session has started.

**CI handoff (ADR-72):** `npm test --prefix frontend` now includes every frontend test
file, with an independent Node 24 CI job. The pending remediation branch is prepared
locally; public publication and hosted execution remain pending. See the
[qualification handoff](docs/qualification/2026-12-12-hosted-ci/README.md).

**Root lint/format (ADR-71):** `python -m ruff check .` and
`python -m ruff format --check .` now pass locally with the existing rules and 100-column
policy. See [scope and preservation](docs/lint-baseline.md). Hosted CI and actual paper
prerequisites remain open.

**Paper-core typing (ADR-70):** `python -m mypy --config-file mypy-paper.ini` checks
91 files and is blocking in its independent CI matrix. See [scope and limits](docs/paper-core-typing.md).
Actual feed/operator and credential-rotation gates remain open.

**Architecture gate (ADR-69):** Use `python -m shared.arch_lint.cli [ROOT]`.
The two legacy checker scripts are removed; invalid scan scopes now fail.
See [commands and limits](docs/architecture-checker.md).

**Secret/export gate (ADR-68):** Offline source/history/artifact scanning and real poison
tests have a separate CI job. See [commands and limits](docs/secret-hygiene.md).
Credential rotation and actual feed/operator qualification remain open.

**Runtime setup (ADR-67):** CPython 3.12–3.14, default 3.14. Install reviewed hashed
runtime/development/build dependencies before the local project; see
[reproducible setup](requirements/README.md). CI tests all supported minors independently
of the existing lint debt. This does not activate a paper session.

NetOS currently implements private trading research and paper-testing infrastructure.
The planned paid product delivers buy/sell signals; customer-account execution is a separate
future decision. See [the product direction](docs/product-direction.md). The current executor's
personal/family-use restrictions remain enforced, and no subscription service is released.
Development follows staged requirements, architecture, design and slice-by-slice implementation.

> **Nothing here has been shown to be profitable, broker-compatible, or ready for live capital.**
> Existing tests and results are primarily synthetic/offline infrastructure evidence. Passing tests
> verifies the exercised behaviors; it does not establish overall correctness or trading skill.

## Status

The [audit remediation plan](docs/audit-reconciliation-and-plan.md#current-feed-and-operator-rehearsal--11-december-2026)
is **not complete**. Its current matrix tracks remaining operating, data, mechanical and
economic gates. [Session-extension decoding](docs/upstox-session-extensions.md) improves
actual-feed evidence while retaining deny-only admission. [Opt-in intraday execution](docs/intraday-execution.md)
now works offline in both existing harnesses; actual-feed paper composition and AI/MCP
remain open. No paper session has run.

[Installed distribution](docs/distribution.md) now includes all application subpackages and
the existing console assets, with isolated wheel-install regressions. Broader mechanical
work remains open.

[Governed intraday closeout](docs/governed-intraday-closeout.md) now adds signed entry
cutoff, risk-checked liquidation and daily-flat observations to the internal-paper path.
[Captured ORB-15 signal binding](docs/governed-orb15-signal.md) now uses explicit finalized
minutes and frozen availability through that path. The explicit
[governed execution mode](docs/governed-orb15-execution.md) adds actual-entry caps and ordered
stop/target exits. A [first-session rehearsal packet](docs/paper-first-session-rehearsal.md)
now locates current recordings and exercises combined supervision/account/operating behavior
in test roots. Actual data/instrument/operator and operating qualification remain open.

| Area | State |
|---|---|
| Stages 0–3 (research, requirements, architecture, design) | Complete (`docs/00`–`05`) |
| Implementation | Slices 0–12 infrastructure delivered; 13A/13B qualification open; 13C prototype under review; holdout commits complete; timestamp, reservation and quote gates implemented; production trust and execution qualification open |
| Execution | Bar/tick simulators, signed authority, exclusive ownership and durable broker evidence. Joint recovery reconstructs accounting, pending reservations and opt-in feed-state/admission history. Actual artifact binding and a current-authority read-only startup verdict are implemented. Opt-in fresh composition, bounded dispatch and independent STOP/expiry heartbeat are implemented. Signed dispatch/feature policy, durable observed risk memory, physical gates and captured-observation decision traces support read-only reconstruction. An opt-in signed account-to-ledger mapping and external four-history action receipts prevent a second root or writer within the pinned operator registry. Signed v2 dispatch also enforces OS monotonic owner/heartbeat deadlines, with independent synthetic SIGSTOP/SIGKILL qualification. Opt-in signed v3 dispatch adds a separate deny-only process monitor, bounded challenge/response and retained terminal denial observations. Bounded synthetic capacity/STOP qualification now passes after checkpoint reuse and durable cancellation batching. Read-only operator preflight and opt-in signed session time/action/storage bounds are implemented. Actual operator provisioning/isolation/receipt retention, coherent rollback, reopening and operating qualification remain open. Raw mapper output remains ineligible |
| AI component | Bounded confidence-only overlay on deterministic Tier-2; no demonstrated economic contribution; Slice 12 synthetic evaluation = Inconclusive |
| Operator console | Local-only (127.0.0.1), read-only, no trading authority |
| Verification | See [remediation progress](docs/remediation-progress.md) for dated commands, counts and remaining gates |

## How to run it

Actual Upstox observations now appear inside the **existing Command Centre**, with the
original navigation, role tiles and workflow ring. Existing recorded runs remain available.
See [actual market observation](docs/live-market-observation.md) for bounded collector/server
commands, the Groww authentication result and remaining paper-execution gates.

The owner has selected ₹10,000 virtual capital and intraday research for the first private
paper-session path. The [ORB-15 research proposal](docs/intraday-research-proposal.md)
includes an offline signal/cost feasibility tool. It performs no backtest or execution;
the existing harnesses now implement an explicit opt-in intraday book-execution model
with partial fills and a daily flat deadline. [ORB-15 research composition](docs/orb15-composition.md)
now adds frozen-prefix checks, actual-entry range-low brackets and scenario sizing.
The [paired comparison facility](docs/orb15-evaluation.md) now evaluates ORB-15, cash and
a fixed-time entry baseline through those same harnesses, with retained failures and a
canonical-input CLI. The owner confirms on 10 December that permitted history and recorded
quote/book-time evidence remain pending. Qualified actual-data results and the governed
paper-session setup remain open.

See **README-DEV.md**. Short version:

```bash
cd ~/Developer/NetOS && source .venv/bin/activate
python tools/build_ui_demo_fixtures.py --out ./.demo-artifacts
python -m console_api --root ./.demo-artifacts
# open http://127.0.0.1:8765/   (Ctrl-C to stop)
python -m pytest -q                         # configured suite, including fixture-based tests
```

## Architecture in brief

Five planes plus an isolated research environment:

0. Governance — signed private-paper authorization/stop boundary implemented; full permissions, deployment isolation and promotion remain open
1. Data — ingestion, validation, staleness, normalization, feature snapshots
2. Intelligence — replaceable brain (Tier-1 buy-and-hold, Tier-2 12-1 momentum, AI overlay); emits `CandidateTrade`, never orders
3. Risk & Execution — deterministic, non-LLM; risk engine RR-1..9, sizing, order lifecycle, reconciliation, broker abstraction
4. Observability — hash-chained decision journal, audit trail
5. Research — walk-forward harness, contamination guards, experiments; no path to live execution

Principles: baseline rigor before AI; self-improvement confined to research and unable to touch risk
rules or the kill switch; plane isolation enforced by an import-graph lint in CI; fail closed.

## Not done / open gates before any live use

- Indian tax classification of frequent/automated trading.
- Current provider/broker terms, commercial data rights, and rules applicable to the intended service.
- Active-session data qualification, history/corporate actions, governance and fresh-process recovery.
- Operator decisions: numeric exposure/drawdown limits, latency bounds, profitability definition.
- No independently verified live performance is established for NetOS in the reviewed artifacts.

## Repository layout

```
governance/ data/ domain/ intelligence/ risk_execution/ observability/ research/ shared/
simulation/ model_providers/    code planes and leaf packages
console_api/ frontend/          read-only operator console (stdlib server + no-build UI)
tools/ scripts/ tests/ docs/    fixtures & evaluations, lint/smoke, test suites, documentation
```

Docs: `docs/00`–`05` stage series (historical, versioned, never silently edited);
`docs/slice-status.md` and `docs/implementation-log.md` for build history;
`docs/operator-console.md` for the console.
See `docs/governed-paper-authority.md` for the signed paper boundary and its remaining gates.
See `docs/paper-session-ownership.md` for exclusive ownership and the conservative restart gate.
See `docs/paper-execution-journal.md` for durable action evidence and read-only reconstruction.
See `docs/paper-settlement-recovery.md` for joint lifecycle/approval and portfolio recovery.
See `docs/paper-pending-reservations.md` for pending-risk reconstruction and current-mark requirements.
See `docs/paper-feed-recovery.md` for durable quality/transport state and consumed-event reconciliation.
See `docs/paper-account-binding.md` for signed account/root mapping and retained action receipts.
See `docs/paper-process-supervision.md` for OS-clock fencing and the synthetic process fault matrix.
See `docs/paper-deny-supervisor.md` for the opt-in runtime denial channel and provisioning contract.
See `docs/paper-capacity-qualification.md` for bounded capacity/STOP evidence and first-session gates.
See `docs/paper-operator-preflight.md` for first-start checks, signed operating bounds and required inputs.

## Disclaimer

Current release: private research software. No investment advice or paid signal service is provided.
