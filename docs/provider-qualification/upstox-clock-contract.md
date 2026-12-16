# Upstox clock qualification — checked 14 December 2026

Private capture, retention and replay permission is already
[owner confirmed](../private-data-use-confirmation.json). The remaining issue is
source timing for **SUNPHARMA, NSE_EQ|INE044A01036**, not permission or possession
of an access token. No provider message has been sent.

| Source | Documented clock | Qualification consequence |
|---|---|---|
| [V3 WebSocket](https://upstox.com/developer/api-documentation/v3/get-market-data-feed/) | `ltpc.ltt` describes last trade; `currentTs` is a message/tick clock. Depth levels have no independently documented per-book update clock. | Current mapper remains UNKNOWN for book time. Do not copy either clock into `book_time`. |
| [Full quotes V3](https://upstox.com/developer/api-documentation/get-full-market-quote-v3/) | Documentation describes snapshots obtained directly from exchanges at request time, but identifies `data.timestamp` as response generation time. | Potential alternative worth clarifying; response generation alone does not establish the required per-instrument book update age, snapshot/cache contract or bounded source observation interval. No REST fallback is qualified. |
| [Full quotes V2](https://upstox.com/developer/api-documentation/get-full-market-quote/) | The timestamp description says when the feeds were updated; it is not explicitly a depth-book update clock. | Rechecked as a possible alternative on 14 December. A generic feed update can reflect non-book fields. Do not treat this as resolution of the source book clock contract or add an automatic V2 fallback. |
| [Intraday candles V3](https://upstox.com/developer/api-documentation/v3/get-intra-day-candle-data/) | Candle timestamp identifies interval start. | No explicit first-publication/finalization/revision guarantee is established by this field. Keep completed-minute execution inputs unqualified. |
| [Market status](https://upstox.com/developer/api-documentation/get-market-status/) and [CAS status definitions](https://upstox.com/developer/api-documentation/appendix/market-status/) | Segment status and CAS-eligible status are separate; `last_updated` describes status changes. `CTS_CLOSE` is around 15:15 IST. | SUNPHARMA is CAS eligible in retained BOD metadata. A segment `NORMAL_OPEN` cannot override `CTS_CLOSE`. Owner selected liquidation at 15:05, flat before 15:10 and expiry at 15:15 in the separate [amendment](../operator-paper-session-cas-amendment.json). These values need account binding and signing; they cannot guarantee fills. |

## Prospective evidence collection implemented

The read-only [REST clock collector](../../tools/upstox_clock_evidence.py) now retains
exact successful response bytes, request/receipt/ingestion clocks and successive
closed-minute versions. The [capture guide](upstox-prospective-evidence.md) provides
the concrete SUNPHARMA command and bounds. Its inspection separates local availability
from unknown source publication, finalization and book age. It emits no executable
bar or quote inputs; every inspection retains zero qualified books/minutes and
`execution_allowed=false`. Manufactured regression tests establish the recorder’s
behavior, not the provider’s contract. No authenticated capture occurred during
this remediation: the required environment variable was absent.

## Exact clarification needed

The owner can submit these two questions through the provider's support channel.
This is prepared text, not an assertion that the provider offers the guarantees:

> For private internal paper trading in NSE_EQ|INE044A01036, which API and field
> establish the source time/age of each instrument's depth book? If V3 REST full
> quotes are synchronous exchange snapshots, please document the source observation
> interval relative to request/response timestamps, caching and freshness bounds,
> including unchanged books, partial updates, reconnects and replayed snapshots.
> Does WebSocket currentTs establish book observation/update time for every included
> instrument, independently of last-trade time? Please distinguish those semantics.

> How can a consumer prospectively establish completion and first availability of
> a one-minute candle, separately from its start label? Please identify finalization
> and publication fields or documented bounds, and the revision/late-trade policy
> for V3 REST candles and WebSocket I1 candles. Can a consumer retain successive
> versions and their first-observed times without treating a later revision as
> available to an earlier decision?

## Acceptance before an actual rehearsal

Retain the dated authoritative answer/specification and raw permitted evidence.
Map only its documented clock semantics; record source publication/observation,
local receipt, ingestion and actual decision times separately. If a different
snapshot contract is established, implement and test it as a distinct explicit
policy rather than relabeling response time as a source update.

Capture from before the opening range through the bounded experiment and closeout.
Verify the selected key, current metadata, explicit REGULAR session and prospectively
available completed minutes. Exercise stale/duplicate/reconnected books, late/revised
minutes, unknown status and clock regressions through the execution composition.
Ensure the exact retained input schedule fits the journal/monitor/operating envelope
before entering. Stop on an ambiguous source contract or incomplete evidence.

Re-downloading final-vintage bars, taking a new raw WebSocket recording, or observing
a currently open market alone does not satisfy these acceptance conditions. No
current recording has been upgraded or silently repaired.
