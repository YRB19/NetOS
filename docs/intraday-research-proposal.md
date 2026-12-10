# ₹10,000 intraday research proposal — 4 December 2026

## Comparative tooling update — 10 December 2026 (ADR-61)

The [paired evaluation facility](orb15-evaluation.md) now supplies cash/fixed-time baselines,
net-of-booked-fee flat-session comparison, retained failures and a canonical-input CLI through
the existing offline harnesses. Permitted history and recorded book-time evidence remain
pending per the owner. No actual-data evaluation, approved numeric operator policy,
profitability or paper session is established. The original proposal below is historical.

## ORB-15 composition update — 6 December 2026 (ADR-60)

The existing screen is now an explicitly configured offline research callable through
both public harnesses, with independent prefix checks and actual-entry range-low stops,
weighted-entry targets and scenario/cash/exposure sizing. See `orb15-composition.md`.
This supersedes the earlier same-day statement that this research adapter is unimplemented.
No strategy promotion, qualified real-data evaluation, actual paper session or approved
numeric operator policy is gained. A gap can exceed the scenario loss budget. Preserve the
original exploratory proposal and earlier arithmetic reports below.

## Execution update — 6 December 2026

ADR-59 now implements the bounded offline execution model through both existing public
harnesses; see [intraday execution](intraday-execution.md). This supersedes the proposal's
4 December statement that all INTRADAY execution is refused. Activation still requires an
explicit policy and qualified canonical inputs; the default refusal remains. The generic
percentage bracket does not implement this proposal's ORB-15 range-low stop geometry or
compose its advisory signal into a production strategy. That is the next research step.
Actual paper composition, approved numeric operator policy and economic evidence remain
open. Preserve the original proposal, its examples and prior reports below.

Status: **exploratory candidate; no profitable strategy established; no execution approval**.
The owner selected this Mac, the NetOS internal broker, ₹10,000 virtual starting capital
and intraday strategy research. “Semi risky but profitable” is the desired outcome, not a
numeric risk approval or an established result. This replaces monthly momentum as the
first-session research direction; existing momentum results and configurations are preserved.

## One candidate: ORB-15, long only

Hypothesis: a completed close above the first 15-minute range might identify continuation
large enough to cover round-trip costs. This is a testable proposal, with no claimed edge.

| Item | Proposed research rule |
| --- | --- |
| Market | One liquid NSE cash-market common share; actual ISIN still to be selected |
| Selection | Freeze one eligible instrument using only prior information, before viewing evaluation returns. Record the dated universe, listing/series, liquidity evidence and exclusions. No retrospective winner selection |
| Data | Finalized, as-traded one-minute OHLCV; UTC BAR_START timestamps; explicit availability evidence and versioned instrument tick size |
| Opening range | High and low of the 15 bars starting 09:15 through 09:29 IST on a qualified regular session |
| Signal | First subsequent completed close strictly above the frozen range high, with close time no later than 11:00 IST |
| Entry | Future execution research must wait until after observed signal availability. Reprice and resize at the first admissible subsequent executable price; never assume a past bar-open fill |
| Stop / target | Range low / twice the entry-to-stop distance above actual entry; conservative tick rounding. Recompute after actual entry and refuse invalid geometry |
| Position | One position, one entry per session, no leverage or shorting; maximum ₹5,000 exposure |
| Modelled loss | ₹100 per trade including both fees and adverse slippage at 10 bps per side; a scenario budget, never a guaranteed maximum loss |
| Cash | At least ₹200 cash reserve, integer shares and entry fees included in affordability |
| Exit | Stop, target or start forced liquidation at 15:15 IST; confirm flat before 15:20. Unknown/unfilled exit invalidates a clean session; never manufacture a closing fill |
| Safety review | Proposed ₹200 daily loss stop and ₹500 drawdown review threshold, including booked costs; neither is implemented or approved by this screen |
| Sensitivity | 0, 5, 10 and 25 bps adverse slippage on each leg; spread, liquidity and gap sensitivity still required |

All numerical rules except starting capital are proposals. Actual instrument, risk/sizing
policy, operating limits, fees, authority dates, keys and retention minima remain unapproved.
NSE's [equity market timing page](https://www.nseindia.in/static/market-data/market-timings)
lists normal opening at 09:15 IST (checked 4 December 2026). A dated exchange calendar and
applicable circulars must qualify each session; this proposal does not authorize holidays,
special sessions, auctions, circuit reopens or derivatives. Our exit times are research choices.

## Implemented experiment: reference-price feasibility

`research/intraday_screen.py` uses the existing `AvailabilityLedger` and `CostModel`.
For each minute, it selects the highest revision available by that minute's close plus
the explicitly configured lag, then freezes the selected observation. Later revisions
cannot rewrite the opening range or a past signal. The fixture uses a two-second lag;
that number is unqualified for Upstox and is not a live clock policy.

The screen blocks on a required missing/late minute, premature finalization timestamp,
unknown availability, wrong source, adjusted prices, off-tick prices or zero volume.
It never substitutes `ingestion_time` for availability. It stops at the first breakout,
retains consumed observations and their prefix digest, and estimates affordable integer
quantity using the **signal close as a hypothetical reference**. No next price or fill is
inferred. Changing any future observation cannot change an already consumed prefix.

The reference target is also hypothetical. Scenario prices use continuous adverse slippage,
not claimed tick-valid executions. Each leg assumes one complete order with the existing
per-order shared cost model. Partial fills, price impact, spread, gap stops, exit sequencing,
cross-instrument budgets, full-day account P&L and forced liquidation are not modelled here.
No executable CandidateTrade, OrderRequest, portfolio, grant or active strategy is produced.

The unchanged `india-equity-v2-2026-03-verified` schedule is explicitly pinned. Its brokerage
and GST-base assumptions remain as documented in [cost-model.md](cost-model.md); this is
not approval of that schedule for the first session or every historical date. NSE's
[levies table](https://www.nseindia.in/static/invest/first-time-investor-sebi-turnover-fees-stt-other-levies)
still lists non-delivery stamp duty of 0.003% on buys and STT of 0.025% on sells, checked
4 December 2026. This limited cross-check does not requalify the entire schedule.

Reproduce the manufactured fixture from the repository root:

```bash
.venv/bin/python -m tools.research_intraday_candidate --synthetic-demo --out /tmp/orb15-new-report.json
```

The output path must be new. This fixture is `SYNTHETIC_ENGINEERING`: 49 hypothetical
shares, ₹101 reference entry, ₹99.50 stop reference and ₹104 target reference. Modelled
stop changes after fees are −₹78.69 / −₹83.62225 / −₹88.5345 / −₹103.27125 at
0 / 5 / 10 / 25 bps per side. These are **scenario arithmetic, not observed returns**.
The 25-bps scenario breaches the proposed ₹100 budget. No probability, win rate or
expected return can be inferred. The fixture's ₹0.05 tick is not a universal equity tick.

For explicit offline canonical input, use `--input /absolute/path/input.json --out NEW_PATH`.
The input schema is `orb15-screen-input-v1`, with `instrument_id`, `source`, UTC ISO
`session_open`, `last_signal_close`, `as_of`, an explicit `ScreenPlan` as `plan` (decimal
strings; scenario list; integer delivery lag), and `observations`. Each observation contains
canonical `MarketData` fields as `market_data`, integer `revision`, nullable ISO
`available_at`, `basis` from `AvailabilityBasis`, and optional `note`. The complete
manufactured input shape is available as `tools.research_intraday_candidate.synthetic_input()`.
Input declarations always remain `UNVERIFIED_INPUT_FEASIBILITY`; they do not certify
rights, time provenance or prices. Reports retain an input hash and selected source hashes.
Malformed inputs retain a FAILED advisory report; existing reports are never overwritten.

## Evaluation protocol before any profitability claim

This document is a local, **unattested exploratory draft**, not a registered confirmatory
protocol. There is no qualified dataset, data purchase, holdout exposure or backtest result.

1. Obtain permitted one-minute history, independently evidenced availability/revisions,
   point-in-time instrument/universe metadata, calendar and corporate-action events.
   Check feed candle-finalization semantics. The owner confirms Upstox permission and
   active-market capture are both pending; no provider connection or message is authorized.
2. Freeze one instrument and rules before inspecting outcomes. Propose 120 chronological
   development sessions, 60 validation sessions and 60 untouched evaluation sessions;
   exact dates depend on qualified data and recorded prior exposure. Register every trial
   and exposure in the existing registries. New parameters/instruments are new trials.
   Independent commitment-time evidence is required for any confirmatory claim.
3. Extend the existing research execution contract in a separately tested batch. Today
   `ResearchConfig` explicitly rejects INTRADAY because square-off is unmodelled. Do not
   bypass that refusal, label a DELIVERY run intraday or build an optimistic alternate
   backtester. Acceptance must cover availability before execution, repricing/resizing,
   gaps through stops, stop/target ambiguity (adverse outcome first absent finer evidence),
   liquidity/partial fills, time-zone/calendar boundaries, missing exits, overnight refusal
   and joint fee-inclusive cash/risk limits through the actual public run path.
4. Compare against the identical-account cash/no-trade baseline and a predeclared simple
   same-session entry/exit benchmark, with identical costs, availability, instrument and
   execution semantics. Report daily returns, independent traded days, net expectancy,
   turnover, maximum drawdown, exposure, failures and day-block uncertainty, including
   all negative trials. Fees, data and hosting expenses need separate reporting.
5. Proposed research advancement screen: at least 30 traded evaluation days, positive
   net result at both 5- and 10-bps scenarios, drawdown no more than ₹500, and a positive
   lower 95% day-block confidence bound for excess daily return over cash. Insufficient
   observations/precision are inconclusive; failed integrity or sensitivity criteria mean
   stop/research again, not silently retune the exposed holdout. These are research
   screening criteria, not an automatic promotion or a proof of independent decisions.

## This Mac and the first paper-session path

Read-only host inspection on 4 December: macOS 27.0.1 arm64, UID 502, checkout venv
Python 3.14.6. `~/Library/Application Support` is owned by that UID with mode 0700;
its ACL includes an everyone-deny-delete entry. Proposed sibling storage under
`~/Library/Application Support/NetOS` does not exist. Approximately 36.6 GB was free
at inspection; no space is reserved. Battery sleep is configured at one minute and AC
sleep at zero; no setting changed and sleep/reboot behavior remains unqualified.

Propose separate controls, account-registry, ledger and monitor-receipts children under
that directory, then pin their actual identities only after provisioning. No directories,
keys or grants have been created. Local filesystem checks do not establish isolated key
custody or independent retention. The original incomplete worksheet is preserved; current
choices and proposed values are in [operator-paper-session-proposal.json](operator-paper-session-proposal.json).

Smallest next engineering experiment: add and qualify intraday execution/square-off in the
existing offline harness using poisoned timing, gap and forced-exit fixtures. Then run the
frozen candidate on qualified history before configuring its bounded paper session. Provider
permission/capture can progress separately. Stop on missing or unverifiable data, inability
to establish a subsequent executable price, unknown exit/account state, budget failure,
unqualified session/tick/fee semantics or exposed holdout. Preserve the failed evidence.
