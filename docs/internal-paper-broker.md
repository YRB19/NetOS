# Indian internal paper broker (Slice 13C)

The raw adapter below remains a simulation component. Phase 3 now has a separate,
explicit `GovernedPaperBroker` with signed operator authorization, expiry/revocation/stop
checks and admission evidence. See [the authority contract](governed-paper-authority.md).
It now requires exclusive ownership of the configured ledger root and blocks empty restart
after possible state changes (ADR-41); see [the ownership contract](paper-session-ownership.md).
The complete governed runner and broker/portfolio/feed recovery remain open.

`risk_execution/broker/adapters/paper_internal.py` - virtual INR, no network, no credentials, no clock, no randomness. Extends `SimulatedBrokerAdapter`
(same lifecycle, idempotency, cancel/reject rules) and replaces only the fill engine (ticks instead of next-bar-open). The bar-open `advance()` is disabled.
Pipeline: 13B `QuoteObservation` -> `simulation/multi_market/paper_feed.quote_to_tick` -> `InternalPaperBroker.on_tick`.
Current model: **`internal-paper-broker-v6`**, requiring explicit quote policy, processing
time, regular session and book-clock evidence, with global expiry on trusted time advancement.
It also binds every order key to the original request (F09/ADR-38), using the shared broker
check before accepting a duplicate. Changed terms raise `IdempotencyConflict`; booked fills,
fees and order state remain intact. V6 adds cumulative order-fee accrual (F13/ADR-39).
See `simulated-broker.md` and the contracts below.

| Assumption (all in `PaperAssumptions`, versioned, recorded per fill) | Behaviour |
|---|---|
| `latency_seconds` | order accepted at t fills only on ticks with `available_time >= t + latency` and `> t` |
| `max_participation` | at most floor(displayed_qty x p) per level; orders share the cap and duplicate delivery cannot replenish it |
| book walk | BUY consumes asks, SELL consumes bids, best first; empty levels skipped; size-weighted price |
| `extra_slippage_bps` | adverse; BUY rounds up, SELL rounds down, to the paisa |
| `allow_ltp_fallback` | off by default; no depth = no fill |
| `order_ttl_seconds` | every trusted clock advance sweeps all instruments; unfilled -> REJECTED; partial remainder -> CANCELLED; strict age > TTL |
| costs | incremental cumulative order components, pinned India schedule, neutral/legacy cumulative views cross-checked before booking |
| `trade_type` | DELIVERY default; intraday-vs-delivery is still an open operator decision (TR-5) |

`INDICATIVE_PAPER_ASSUMPTIONS_V1` (1 s latency, 2 bps, 50% participation, 300 s TTL) is **uncalibrated round numbers** and says so in its id. There is no default
in `InternalPaperConfig`: assumptions must be passed explicitly. Not modelled: queue position, impact beyond the depth walk, auctions, circuits, freeze quantity,
settlement, margin, corporate actions, limit orders (rejected), short selling beyond position (rejected). `verify_ledger()` recomputes cash, positions and
average cost only from the fill records and diffs them against the ledger. Paper P&L is conditional on these assumptions and is not evidence of tradable profit.

## Quote replay contract — 30 November 2026 (ADR-35)

`internal-paper-broker-v2` records `tick_replay_policy=quote-content-and-source-once-v1`
in its assumptions payload and its own version in fill reports. Cost schedules and
historical artifacts remain unchanged.

Each execution-content identity is processed once per broker instance: instrument,
currency, venue, UTC event instant, LTP and ordered depth levels. Decimal scale and timezone
representation do not create different identities. Receive time, capture reference,
raw-frame hash, provider and provenance labels cannot make identical execution content
executable again. A quote seen with no orders or before latency eligibility is also spent;
later orders must wait for a distinct quote. Old duplicates never move the clock backward;
later delivery advances receive time and preserves matching-instrument expiry checks.

The feed bridge now preserves provider, venue and raw-frame hash. Nonempty source references
and raw-frame hashes bind immutably to execution content, scoped by provider/instrument.
A conflicting binding is rejected and recorded in `rejected_ticks`; duplicates increment
`duplicate_ticks` and produce no fill reports or cash/position effects. Different instruments
in one raw frame keep separate liquidity. These supplied identities are consistency checks,
not cryptographic proof of market truth or feed quality.

Last-trade time alone is not a book sequence. A changed book at that same time can be a
distinct observation. Conversely, identical content returning after an intervening update
is conservatively suppressed without a qualified independent update identity. This may
underfill a genuine replenishment; it does not establish queue or market-impact realism.

The seen-content and alias registries live only in memory, retain all entries and are not
evicted. **Durable restart reconstruction, bounded session state and single-writer ownership
remain open.** A newly constructed broker is not replay-safe from this change alone.
F03's execution gate is implemented in v3 below; provider clock qualification remains open.
F04's global heartbeat component is implemented in v4 below. Independent scheduling,
the governed runner and production fee qualification remain open. F09's request binding is
implemented in v5 and F13's order accrual in v6; broker restart persistence remains open.

## Execution quote admissibility — 1 December 2026 (ADR-36)

`ExecutionQuotePolicy` is a pure, frozen, content-hashed input with no numeric defaults.
It declares permitted instruments/venues, allowed book-clock bases and separate maximum
receive age, book age, book-to-receipt lag and LTP age. All durations are explicit
nonnegative timedeltas. Only regular-session execution is modelled. The broker's
assumptions payload records the complete policy/hash, or `None` when unconfigured.

`QuoteObservation` now carries optional `book_time` and `book_time_basis`; the existing
event time retains its last-trade meaning. No mapper automatically substitutes receipt,
ingestion, last-trade or frame `currentTs` for a qualified book clock. The current mapper
therefore emits `None` / `UNKNOWN` and its raw output **cannot execute** through this gate.
`SOURCE_BOOK_UPDATE` requires a provider-semantic qualification outside this code change;
`SYNTHETIC_DECLARED` is accepted only on explicitly synthetic observations. A supplied label
is not independent proof of its semantics or operator approval.

Both boundaries enforce checks:

```python
checked = quote_to_tick(quote, policy=policy, now=conversion_time)
reports = paper.on_tick(checked, now=processing_time)
```

Conversion raises `ExecutionQuoteRejected` with reasons on missing/invalid evidence. It
retains canonical quality findings, lane, session, ingestion/book clocks and source
identity. The broker independently checks its own configured policy at consumption time;
a permissive or earlier conversion does not authorize a later fill. Missing policy/time,
unknown or unsupported context, non-regular session, canonical quality findings, missing
book time/basis, invalid chronology, excessive ages/lag, non-finite/nonpositive prices,
negative/fractional/bool depth quantities, unordered levels and crossed books cannot fill.
Per-instrument/venue book clocks cannot move backward. Quote rejections are recorded;
they do not fabricate fills or sale proceeds.

A fresh book can execute despite an old last trade. If explicit LTP fallback is needed
for the order's empty side, `max_ltp_age` applies separately; the presence of a fresh bid
cannot make a stale LTP executable for a buy. Latency still requires a new eligible
received observation. Fill time is processing time, with original receipt/book time,
book basis and actual broker policy hash retained in each new `PaperFillRecord`.

Test fixtures explicitly declare synthetic clocks, sessions and limits. Their fixture
subclass injects processing time; production `on_tick()` supplies no such default.
Mapped-feed positive fixtures are labelled synthetic when enriched with test metadata.
This is neither real provider qualification nor an active-session replay. `FeedPipeline.usable()`
continues to describe valid receipt coverage and is not execution authority. Live/replay
book semantics, thresholds, calendar/session freshness, provider rights, independent heartbeat
scheduling, durable recovery and governance remain prerequisites for an unattended session.

## Global order expiry — 1 December 2026 (ADR-37)

`internal-paper-broker-v4` records `expiry_policy=all-orders-on-trusted-time-v1`.
`heartbeat(now)` normalizes the injected clock to UTC and expires every ACKNOWLEDGED or
PARTIALLY_FILLED order whose age is strictly greater than its configured TTL, across all
instruments. It returns the newly terminal `OrderStatus` snapshots in submission order.
UTC normalization keeps elapsed age monotonic across local timezone clock changes.
Unfilled orders become REJECTED; only partial remainders become CANCELLED. Booked fills,
fees, cash, positions and pending settlement evidence are preserved. Transition times
record when expiry was observed; deadlines are not backdated.

`set_simulated_time(now)` delegates to the same sweep. `on_tick(..., now=now)` advances
trusted processing time before currency, quality, replay or instrument checks, so an
invalid or other-symbol quote cannot suppress expiry. Source quote timestamps never
stand in for the processing clock. Missing processing time cannot advance it. New
out-of-order time remains an error; a previously seen old duplicate cannot rewind it.

The existing strict `age > TTL` boundary is retained, using Decimal seconds derived from
integer microseconds rather than float comparison. A configured TTL must be a finite
positive Decimal. `None` retains the explicit no-expiry option; no production value is
selected. Repeated heartbeats return no repeated terminal transitions and never create
fills. A fresh quote after a missed-heartbeat gap first expires overdue orders, preventing
a late fill. New orders use their own acceptance time.

The caller must schedule heartbeats independently of feed traffic and journal/reconcile
terminal statuses through the existing lifecycle contract. Status polling can recover a
missed return value while the broker remains in memory. There is **no background timer or
complete governed session runner** here. Process death, shutdown policy, durable order/
accepted-time recovery, fresh-process replay protection, state capacity and single-writer
ownership remain open. This change qualifies the exercised component, not an unattended session.

## Cumulative order-fee booking — 1 December 2026 (ADR-39)

`internal-paper-broker-v6` declares `india-order-cumulative-components-v1` in its
assumptions payload and each new fill's evidence. Sum exact executed turnover per order,
evaluate each component with the pinned calculator's existing paisa HALF_UP rounding,
then charge only its increase since the previous successful fill. All six components
use order scope under this simulation convention, including GST. A capped brokerage fee
does not reset on another tick; nonzero delivery-flat brokerage applies on the first fill
only. New orders have separate caps. Charges never include the unfilled request quantity.

Broker reports contain incremental charges and fill turnover; neutral paper records match
those increments and retain the booking policy. Charge notes retain cumulative executed
turnover and total cost. Cancellation, expiry, insufficient cash/position, duplicate quotes
and order retries cannot add fees or advance the accumulator. Existing portfolio/lifecycle
settlement uses those reports without recomputing isolated-fill fees.

This does not select a production trading style or broker tariff. Per-day/per-security,
per-fill and delivery-debit charges need separate qualified policies; contract-note rounding
has not been verified. Historical calculators, schedules and artifacts are preserved.
`verify_ledger()` still checks accounting from booked reports, not an independent tariff.
The fee state is in memory and needs durable restoration with the rest of the broker.

## Opt-in durable component — 2 December 2026 (ADR-42)

`DurablePaperBroker` adds signed configuration identity, mandatory ownership and fsynced
intent/effect records. Offline replay reconstructs exact broker state, including cumulative
fees and consumed quotes, but returns read-only queries and keeps restart blocked. The raw
`InternalPaperBroker` and in-memory `GovernedPaperBroker` retain their API and do not become
durable implicitly. Lifecycle/portfolio/feed recovery and reconciliation must precede any
reopening path. See `paper-execution-journal.md` for composition, limits and crash tests.

## Joint accounting recovery — 2 December 2026 (ADR-43)

An opt-in settlement coordinator now checkpoints lifecycle and portfolio state together,
linked to durable broker heads. Offline joint inspection rebuilds all three and verifies
consumed approvals and exact financial effects, preserving actual cross-order execution
chronology. It writes no recovery verdict into the ownership marker and cannot reopen a
session. Feed/pending-risk recovery remains open; see `paper-settlement-recovery.md`.
