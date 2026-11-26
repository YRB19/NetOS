# Indian internal paper broker (Slice 13C)
`risk_execution/broker/adapters/paper_internal.py` - virtual INR, no network, no credentials, no clock, no randomness. Extends `SimulatedBrokerAdapter`
(same lifecycle, idempotency, cancel/reject rules) and replaces only the fill engine (ticks instead of next-bar-open). The bar-open `advance()` is disabled.
Pipeline: 13B `QuoteObservation` -> `simulation/multi_market/paper_feed.quote_to_tick` -> `InternalPaperBroker.on_tick`.

| Assumption (all in `PaperAssumptions`, versioned, recorded per fill) | Behaviour |
|---|---|
| `latency_seconds` | order accepted at t fills only on ticks with `available_time >= t + latency` and `> t` |
| `max_participation` | at most floor(displayed_qty x p) per level; liquidity consumed is not reusable by another order on the same tick |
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
