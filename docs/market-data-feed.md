# Market-data feed layer (Slice 13B)

```
transport (feed_transports/, network+token)  ->  FeedFrame | TransportEvent
   -> FeedPipeline: 1) capture raw bytes (hash-chained)  2) FeedSupervisor  3) provider mapper
   -> QuoteObservation (neutral) | SessionStatusEvent | MapRejection
   -> optional: candle_to_live_observation -> existing QualityEngine / ObservationStore
```
| Piece | Module | Network? |
|---|---|---|
| Canonical quote + validity findings | `data/live/quote.py` | no |
| Contracts, bounded reconnect, fail-closed supervisor | `data/live/feed_contract.py` | no |
| Upstox V3 decoder + mapper | `data/live/upstox_v3.py` | no (clock injected) |
| Raw capture / verified replay | `data/live/capture.py` | no |
| Pipeline | `data/live/feed_pipeline.py` | no |
| Upstox transport (authorize, socket, resubscribe) | `feed_transports/upstox_v3.py` | yes, leaf package |
| Operator composition | `tools/upstox_feed_capture.py` | yes (capture mode) |

**Field mapping (Upstox V3 -> canonical).** `ltpc.ltp->ltp`, `ltpc.ltt->event_time` (assumed epoch ms), `ltpc.ltq->ltq`, `ltpc.cp->prev_close`,
`atp->avg_traded_price`, `vtt->volume`, `tbq/tsq->total_buy/sell_qty`, `marketLevel.bidAskQuote[]->depth` (all-zero level kept and flagged
`empty`), `marketOHLC.ohlc[]->candles` (interval label passed through; `ts` semantics unverified), frame receive time -> `available_time`,
mapper clock -> `ingestion_time`, `marketInfo.segmentStatus` -> `SessionStatusEvent` + stateful session on later quotes (`CLOSING_START` left
UNKNOWN). Option greeks / OI / IV fields are decoded but not mapped (equities only).

**Fail-closed rules.** Unknown instrument, missing/zero/implausible `ltt`, decode error, no LTPC -> recorded `MapRejection`, never an invented
value or substituted time. Only `FeedState.LIVE` is usable; a reconnect alone is not (a new frame is required); auth failure or an exhausted retry
budget is sticky until an explicit operator `reset()`. No silence/retry defaults exist.

**Security.** Token only inside `feed_transports`; the one-time wss URL is a local variable, never logged/stored/put in an exception (messages
redacted, causes dropped); the capture writer refuses credential-like event text. Captures are git-ignored. The Analytics Token cannot place orders.

**Operator step still required (13A gate).** During an NSE session run `tools/upstox_feed_capture.py capture ... --seconds 300`, review the
summary (inter-arrival distribution, LTP changes, empty depth, rejections), then choose `--max-silence-seconds` and the reconnect budget.
