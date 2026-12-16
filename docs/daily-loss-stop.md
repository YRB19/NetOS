# Governed INR 200 daily-loss stop — ADR-73

14 December 2026. The owner selected an INR 200 daily-loss stop for the INR 10,000
virtual account. This contract covers one fresh, signed, dated captured ORB intraday
session. It does not provision an account or qualify market data.

## Explicit binding

Set `CapturedOrb15Policy(execution=True, daily_loss_limit=Decimal("200"), ...)`.
The limit must be an explicit finite positive Decimal no larger than signed starting
capital. Signal-only mode cannot claim this execution rule. The limit, valuation contract
and implementation fingerprint enter the component payload and strategy identity. Removing
or changing the limit requires newly bound operator-owned configuration and authority.
No planning-file value is loaded as an executable default. Legacy policies with `None`
retain their earlier behavior and do not enforce this daily-loss contract.

## Loss observation

The immutable baseline is the broker's signed initial cash, already checked against the
ORB plan. It is not peak equity, average entry, an unfinished candle close or a daily-reset
clock supplied by research. For this long-only single-instrument session:

`loss = initial cash - (actual cash + held shares * adverse bid mark - estimated exit fee)`

Actual cash includes every booked BUY/SELL fee using the existing cumulative order-cost
policy. Held shares use the best positive displayed bid from the bound instrument/source/
venue, with current execution eligibility, adverse broker slippage and downward plan-tick
rounding. Book time cannot regress relative to the prior held observation. Missing or
unusable held-book inputs cannot establish an acceptable valuation or admit new risk.
Flat positions need no hypothetical quote or exit fee; actual cash establishes the loss.

The exit fee estimates a standalone order for the remaining holding using the signed
schedule. It is never booked. It can exceed the incremental fee on a partially filled
existing exit order. The whole position is marked at the bid without promising sufficient
displayed capacity to sell it all. This defines a conservative fee/slippage adjustment to
the bid mark, not a worst-case loss bound or guaranteed liquidation value.

Observe with the existing risk valuations: after healthy exposed captures, before and
after quote execution, and before each candidate's risk evaluation. A new BUY fill's
fees/spread can therefore breach the threshold in the post-fill observation. Preserve that
actual fill; stop subsequent entry rather than inventing a rejected or reversed fill.

## Latch, cancellation and exit

Loss **at or above INR 200** latches for the entire session. Keep the first breach and
latest observation separately. Rebounds, profitable exits, duplicate books, empty positions
and idle pulses cannot clear it. Existing session deadlines prevent carrying the policy
into another date, and used account/ledger roots remain non-reopenable.

The original owner cancels pending BUY remainders in a recorded safety action. The latched
daily stop supplies a `DAILY_LOSS` trigger to the existing zero-allocation exit candidates.
It takes precedence as the exit reason if the range-low/target bracket is also triggered.
Ordinary risk/sizing, rate/quantity limits, authority/STOP, independent supervision,
operating duration/headroom and session deadlines remain binding. Automatic exit decisions
consume the existing operating action budget. The cancellation action creates no order
or fill and does not consume a new-risk action.

An exit accepted on the breach's book cannot fill from that book. Only a later eligible
book with actual available liquidity can fill it. Partial exits, unavailable liquidity,
risk refusal, STOP, expired authority and failed cleanup can leave residual positions.
The existing daily closeout reports those quantities truthfully. Realized loss can exceed
INR 200 across a gap or failed exit; a stop is not an exact loss cap.

## Durable evidence and reconstruction

Each existing VALUATION event includes the daily observation; action pre/post memory retains
the latch. Read-only recovery replays broker cash/fills/fees and mapped feed prefixes, then
recalculates every daily observation using the same signed contract. It rejects missing,
changed or reset daily fields even in a re-chained file. Recovered decision traces apply
the same daily trigger, and BUY dispatch receipts after a latch are invalid.

`PaperDispatcher.status()["daily_loss_state"]` exposes the current state, and read-only
`RecoveredRiskMemory.daily_loss` retains its canonical JSON bytes. Recovered ORB state
includes the daily trigger and observation. Status is not a signing capability. Failed
evidence writes retain actual effects and incomplete-state uncertainty; recovery never
repairs or reopens a used session. Original artifacts are not migrated.

## Acceptance and next experiment

Exercise 199.99/200/200.01 loss observations, actual fee-inclusive fills, entry cancellation,
later-book and partial exits, rebounds/duplicates, INR 10,000 gap accounting, unusable books,
STOP, changed/omitted limits, failed evidence writes and fresh-process recovery with byte
preservation. Rehearse the stop with signed TEST-ONLY account/control roots, an independent
monitor and operating limits. These are engineering cases, not an actual operator or feed
qualification. Current counts and receipts belong in [remediation progress](remediation-progress.md).

Next, bind the selected settings and remaining instrument/fee/session/operating inputs for
the actual operator packet. Clock-qualified books/finalized minutes and host/retention
rehearsal remain required. Stop on ambiguous source clocks or authority, incomplete evidence,
risk refusal, fabricated exits or uncertain accounting/flatness.
