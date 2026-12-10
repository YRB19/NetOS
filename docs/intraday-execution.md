# Opt-in intraday execution — ADR-59, 6 December 2026

## Paired-evaluation extension — ADR-61, 10 December 2026

[Paired ORB-15 evaluation](orb15-evaluation.md) now reuses this execution model for the
ORB, cash and first-post-range-close arms. Input checks reuse the same validators and
arrival index; book admission and capacity rules are unchanged. Missing/failed exits retain
null net results and suppress the comparison. Qualified actual inputs and paper operation
remain open; earlier sections below retain their dated scope.

## ORB-15 extension — ADR-60, 6 December 2026

An optional explicit `IntradayPolicy.orb15=Orb15Spec(...)` now composes the existing screen
with both public offline harnesses. Its frozen range-low bracket replaces the generic
percentage stop; targets and scenario caps use actual entry fills. Prefix checks and a
non-increasing total entry share ceiling prevent revision/substitution or later price
changes from enlarging an accepted entry. See [ORB-15 composition](orb15-composition.md).
Generic intraday/delivery defaults and their identities remain; no actual paper activation.
The ADR-59 contract and its dated limitations below are preserved as that batch's record.

This is an **offline, deterministic execution model inside the existing harnesses**.
It implements one India-equities instrument in one explicit India-local session. It is
engineering evidence, not a paper operation, qualified provider feed or profitable strategy.
The existing frontend and its stored runs are preserved. No AI/MCP service is connected.

## Public entry points and activation

`ResearchHarness(availability=ledger, execution_quotes=quotes).run(...)` and
`PipelineHarness(availability=ledger, execution_quotes=quotes).run(..., pipeline)` use
`IntradayReplay` only when `ResearchConfig` explicitly contains all three:

- `trade_type=TradeType.INTRADAY`;
- `execution_assumption="NEXT_OBSERVED_BOOK_INTRADAY_V1"`;
- `intraday=IntradayPolicy(...)`, with `carry_forward_marks=False`.

The pipeline's `SimulatedBrokerConfig` must also specify `TradeType.INTRADAY`. Omitting
this contract retains the existing INTRADAY refusal. A delivery run cannot carry an
intraday policy. Default delivery behavior, payloads and identities remain unchanged;
historical journal comparison and broker test hooks are regression-checked. Intraday
versions are `research-harness-v2-intraday-v1` and `simulation-pipeline-v3-intraday-v1`.
Policy, availability-ledger and execution-quote inputs participate in identity/comparison.

`tests/remediation/test_intraday_execution.py` contains executable public-path examples.
All fixture prices, session clocks, fees' inputs and risk settings there are manufactured
engineering inputs. They approve no actual instrument, session, financial limit or policy.

## Required evidence and policy

Every `IntradayPolicy` field is mandatory: UTC-aware `session_open`, `entry_cutoff`,
`square_off`, `flat_deadline`; `calendar_ref`; positive integer `bar_seconds`,
`max_book_age_seconds`, `max_signal_age_seconds`; finite Decimal `tick_size`,
`stop_fraction`, `target_multiple`, `participation_fraction`, `slippage_bps`; and explicit
`book_time_basis` other than UNKNOWN. Clocks must increase strictly and belong to one
India-local date. Calendar references are declared inputs, not independently verified
exchange-calendar evidence. The caller must qualify the actual date, hours and instrument.

Source bars must have known availability, as-traded prices and a declared BAR_START
contract: `available_at >= bar.timestamp + bar_seconds`. All features resolve through the
existing availability ledger at the decision clock; the final-vintage data cannot substitute
for unavailable observations. The evaluation window must cover the entire declared session.
Dynamic multi-instrument universes are refused by this first version.

Execution inputs are canonical `QuoteObservation` records, separate from feature bars.
Require India equities, INR, REGULAR session, valid chronology, explicit book time/basis,
book age inside the explicit bound, positive on-tick two-sided top prices and positive
quantities. Invalid evidence fails the run. Provenance is retained in the report; a caller's
SYNTHETIC or REGULAR label does not establish provider qualification. The existing Upstox
UNKNOWN fence is unchanged and therefore cannot silently activate this path.

## Decisions, fills and accounting

Arrival times drive evaluation. An accepted candidate can fill only on a strictly later,
new, eligible observed book: BUY at ask and SELL at bid, adjusted adversely by the explicit
slippage and rounded adversely to tick. There is no execution at a prior bar open or at the
signal's own quote. A newly received duplicate packet, non-increasing book timestamp or
already consumed book does not replenish liquidity. Only top-level quantity multiplied by
the declared participation fraction is usable; integer quantities consume it once.

Research accounting rechecks the target allocation against current marks/price and
fee-inclusive cash. Pipeline fills additionally re-evaluate the existing risk engine and
sizing with the current universe, book, portfolio, other reservations and latched drawdown.
A fill recheck is not a new order-rate submission. Original accepted quantity ceilings
can only shrink. Existing kill-switch, account-scope and risk policies remain enforced;
a forced exit does not override a veto.

Shared pinned **INTRADAY** costs accrue cumulatively per order across partial fills, and
only the incremental cost is booked. If fees make even the last share unaffordable,
the broker refuses it without a zero-quantity accrual, cash change or liquidity use.
The fee schedule is unchanged. Research partial
fills have distinct decision evidence; pipeline rechecks have separate journal event keys.
Held positions are marked at bid only while the actual book timestamp remains fresh;
receipt time cannot refresh book age. Missing held marks fail rather than carry stale prices.
The signal-age setting bounds feature bars at decision time; it is not a separately
qualified accepted-order TTL. Remaining entries are bounded by the explicit cutoff.

## Brackets and flat deadline

One entry attempt per instrument/session is supported. A stop or target is checked against
the ordered observed bid relative to average entry price, using the explicit stop fraction
and target multiple. This generic percentage bracket does **not** implement ORB-15's
range-low stop geometry or create a production strategy adapter. No OHLC-only fill or
optimistic intra-bar ordering is inferred. Trigger prices are decisions, not guaranteed fills;
a stop can fill lower on the next eligible book. Sparse quotes cannot establish events
between observations. This limitation must be accepted/qualified for any research claim.

Remaining entry quantities are refused at cutoff or on a bracket trigger before another
entry fill. Square-off emits a deterministic SELL through the existing path. Exits can be
partial and still require a strictly later eligible book. If the portfolio is not flat at
`flat_deadline`, the run fails with actual remaining positions; no closing price/fill is
invented. A flat no-trade run is possible, but does not establish execution coverage.

## Qualification and next experiment

The [dated verification record](qualification/2026-12-06-intraday-execution/README.md)
separates synthetic engineering checks from operating and economic evidence. This batch
does not connect the governed `InternalPaperBroker`, provision a signed operator session,
qualify real source/book-time/finalization/calendar semantics, or establish restart/rollback
coverage for this intraday composition. It changes no default financial or authority policy.
No provider/account API or actual order is used.

Next: compose the predeclared ORB-15 signal and its specified stop geometry with this
execution interface, using permitted, qualified same-session data and current instrument
metadata. Compare a cash baseline and fixed same-session benchmark under identical costs.
Keep actual-feed paper operation blocked until source rights, timestamps, session state,
operator policy, signed provisioning and independent retained evidence are qualified.
Stop on unknown availability/session/book, stale held marks, violated budget/risk or an
unfilled exit; record failures and negative outcomes. AI/MCP research access remains a
separate bounded interface to the existing tools, with no trading-authority bypass.
