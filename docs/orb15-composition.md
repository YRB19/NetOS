# ORB-15 research composition — ADR-60, 6 December 2026

**10 December 2026, ADR-64:** [Captured ORB-15 signal binding](governed-orb15-signal.md)
now closes the governed feature/candidate boundary. Actual-entry scenario caps and range-low
stop/target execution in that broker remain open; the offline execution contract is not
inherited. Earlier descriptions below retain their scope.

## Evaluation extension — ADR-61, 10 December 2026

The [paired evaluation facility](orb15-evaluation.md) now adds declared cash and fixed-time
entry arms, structural checks and an explicit canonical-file CLI. The default ORB selector
and its contract remain; the fixed-time arm has a separate identity. Actual input evidence
is still pending. This is comparison tooling, not qualified economic evidence or paper use.

The existing ORB-15 feasibility screen now connects to both existing offline harnesses.
`research.orb15.Orb15Strategy` emits a deterministic `CandidateTrade`; `IntradayReplay`
independently checks its source prefix, resizes at a later executable book and manages
range-low brackets. This is a research callable, not a promoted strategy, governed paper
session, AI/MCP service or profitability result. The original frontend is unchanged.

## Explicit composition

Construct `Orb15Spec(instrument_id, source, last_signal_close, plan)` using an explicit
`ScreenPlan` from `research.intraday_screen`. Set `IntradayPolicy.orb15=spec`; construct
`Orb15Strategy(ledger, spec, session_open=policy.session_open, costs=cost_model)` and supply
that callable to the existing public `ResearchHarness.run` or `PipelineHarness.run`.
Both harnesses need the same availability ledger and separate canonical execution quotes.
Use the existing pipeline's explicit journal factory; tests use a labelled in-memory test
double, not evidence of durable paper operation. No broker or authority handle reaches the
strategy. No new order endpoint or service is added.

All ADR-59 intraday requirements still apply. ORB additionally requires one-minute bars,
an explicitly pinned source/instrument, minute-aligned signal boundaries, and a last
signal decision strictly before the entry cutoff. The plan's capital, cost schedule, tick
and target multiple must match execution configuration. The declared stop-sizing slippage
must cover the execution slippage setting. Construction/validation does not certify the
actual source, calendar or fee schedule for an intended use.

There are no new default financial values. ₹10,000 is the owner's selected virtual capital;
other values in the proposal and synthetic tests remain research assumptions. In ORB mode,
the range-low rule replaces `stop_fraction`; the shared target multiple is checked for
consistency. Default delivery and generic intraday policies retain their earlier payloads,
run identities and pipeline configuration identity. ORB uses strategy contract
`orb15-range-low-actual-entry-v1` and harness suffix `-intraday-v1-orb15-v1`.

## Frozen source decisions

Reuse `screen_session`; do not fork its signal algorithm. Resolve each required minute at
its own close plus the declared lag and freeze that selected revision. Add these decision
clocks to the replay, even when no quote arrives at the signal time. A late/missing required
minute blocks the run; a later arrival cannot repair an earlier missed decision. Known
revisions before a minute's deadline can change the frozen range. Revisions after it cannot
rewrite the signal, stop or consumed prefix, even if visible at the later entry time.

The opening range is the first 15 completed bars; the signal is the first subsequent close
strictly above its high within the declared signal window. Strategy/candidate IDs bind the
versioned policy and consumed source prefix. Replay rejects an unrelated BUY or one produced
from another ledger prefix, even if its instrument and timestamp appear plausible. Its
report retains the screen, selected observations and prefix hash. NO_SIGNAL and
UNAFFORDABLE remain explicitly labelled flat no-trade outcomes. BLOCKED source evidence
fails the run. None of these outcomes establishes an economic edge.

## Actual-entry sizing and geometry

BUY still requires a strictly later eligible book, with all ADR-59 freshness, tick,
participation, liquidity and replay checks. Risk/sizing remains authoritative in the
pipeline: for example, a 50% research allocation is rejected by a 40% operator risk policy.
The implementation does not change that policy to make the strategy pass.

At each proposed entry fill, cap quantity by all existing accepted/risk/sizing limits plus
three explicit research constraints: maximum entry exposure, fee-inclusive cash reserve,
and modelled round-trip stop loss. Calculate the latter from actual aggregate entry
turnover, cumulative executed-order BUY costs, a tick-rounded adversely stressed range-low
exit, and shared INTRADAY SELL costs. These are research constraints, not a new operator
risk policy. The hypothetical stop sale is not booked as a fee or a fill.

The total share ceiling established at the first eligible entry book can only shrink.
Liquidity-limited partial fills may consume that remaining allowance; a cheaper later book
cannot enlarge it. Once held quantity reaches the ceiling, refuse the unused entry remainder
before another fill, recording ORB_ENTRY_LIMIT_REACHED. A bracket trigger or cutoff also
refuses pending entry quantities. Each proposed-cap check is retained separately from the
actual fill evidence. A first entry with invalid range-low geometry or no feasible share
fails rather than silently waiting for a more favorable later price.

Stop = frozen opening-range low, rounded down to tick. Target = actual weighted average
entry + the declared multiple × (average entry − stop), rounded down to tick. Recompute
from actual partial fills; require `0 < stop < average < target`. Ordered observed bids
trigger the exit; the fill still waits for a later book and can gap through the stop.
The existing square-off and flat deadline remain enforced. Forced exits bypass no risk veto.

**The scenario budget is not a guaranteed loss cap.** A manufactured gap test deliberately
produces a loss greater than its ₹100 scenario allowance while accurately recording the
later fill, fees and loss. Quotes cannot prove events between observations. No OHLC stop
ordering, queue priority, price impact or actual operating qualification is inferred.

## Verification and next experiment

Reproduce synthetic engineering tests from the existing checkout:

```bash
.venv/bin/python -m pytest -q tests/remediation/test_orb15_composition.py
```

See [dated verification](qualification/2026-12-06-orb15-composition/README.md). The tests
use manufactured bars/books, clocks, risk policies and a single declared instrument.
No historical performance result, qualified actual dataset, provider/account API or paper
session is created. Original artifacts, old qualification reports and default policies are
preserved. The paid-signal product scope and its separate gates remain unchanged.

Next: qualify permitted canonical history and source/book/finalization/calendar metadata,
then evaluate this frozen strategy against a declared cash baseline and a simple same-session
benchmark under identical costs and execution assumptions. Record every trial, failed day
and prior data exposure; independent commitment is required before confirmatory claims.
Actual-feed/governed internal-broker composition, operator limits/provisioning/retention,
recovery/operating qualification and bounded AI/MCP research access remain open. Stop on
unknown evidence, prefix disagreement, risk/budget failure or an unfilled exit. The audit
remains incomplete; no actual trading activation follows from this composition.
