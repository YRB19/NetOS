# Indian internal paper broker (Slice 13C)
`risk_execution/broker/adapters/paper_internal.py` - virtual INR, no network, no credentials, no clock, no randomness. Extends `SimulatedBrokerAdapter`
(same lifecycle, idempotency, cancel/reject rules) and replaces only the fill engine (ticks instead of next-bar-open). The bar-open `advance()` is disabled.
Pipeline: 13B `QuoteObservation` -> `simulation/multi_market/paper_feed.quote_to_tick` -> `InternalPaperBroker.on_tick`.

| Assumption (all in `PaperAssumptions`, versioned, recorded per fill) | Behaviour |
|---|---|
| `latency_seconds` | order accepted at t fills only on ticks with `available_time >= t + latency` and `> t` |
| `max_participation` | at most floor(displayed_qty x p) per level; orders share the cap and duplicate delivery cannot replenish it |
| book walk | BUY consumes asks, SELL consumes bids, best first; empty levels skipped; size-weighted price |
| `extra_slippage_bps` | adverse; BUY rounds up, SELL rounds down, to the paisa |
| `allow_ltp_fallback` | off by default; no depth = no fill |
| `order_ttl_seconds` | unfilled -> REJECTED; partially filled remainder -> CANCELLED |
| costs | neutral India model, pinned schedule, cross-checked against legacy (mismatch refuses to book) |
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
Quote validity/session/age enforcement (F03), global heartbeat expiry (F04), order retry
payload conflicts (F09), partial-fill fee scope (F13) and the governed runner remain open.
