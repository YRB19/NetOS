# Actual market data in the existing NetOS frontend

4 December 2026. This is a read-only observation session, not an execution session.

Use the existing `console_api` server, `frontend/public/index.html`, stylesheet, application
controller, command-centre panels and eight-stage workflow ring. The original entry HTML
and stylesheet are byte-identical to `749edd5`. The temporary standalone `live.html`,
`live.css` and `live.js` were the wrong UI choice and have been removed at the owner's
direction. No alternate frontend replaces the original application.

## Start and inspect

The existing local `.demo-artifacts` root contains four full run directories, four journal
directories and five run-list entries (including entries discoverable outside full run
directories). All **66** original artifact files are preserved byte-for-byte. Their
synthetic labels remain on recorded views. Actual observations have independent provider
provenance; the replay-root demo marker does not label the actual-observation view.

From the checkout, use separate processes:

```bash
.venv/bin/python -m console_api --root .demo-artifacts
.venv/bin/python -m tools.live_market_observer --root .demo-artifacts \
  --credentials indian_market_api_probe/.env --seconds 300
```

Open **http://127.0.0.1:8765/#/**. No Node build or new frontend server is needed.
The credentials file must already exist locally; never paste credentials into chat.
The observer accepts a bounded duration of 1–1800 seconds and makes only read-only Upstox
market-data GET requests. It does not instantiate a broker, place orders or issue grants.
It currently observes one fixed diagnostic instrument, Reliance; this does not select it
for the actual paper strategy or constitute investment advice.

The fixed `/api/market-observation` endpoint reads the observer's local snapshot; the
console never receives a token and forces `execution_authorized=false`. The existing
Command Centre prefers actual observations when no recorded run is explicitly selected.
Explicit recorded runs retain their original replay views. Run explorer and the existing
decision, risk, research and audit views remain available for recorded artifacts.

The existing UI refreshes actual observations without a page-loading flash, keeps the
selected workflow stage, escapes provider fields and labels stale/stopped/error observations.
The reader role reports current transport observations; it does not claim the exchange is
open. A separate market-state banner distinguishes closed/auction states. No portfolio,
equity, fills, trade events or AI activity are invented from quotes. Budget means the owner's
planned ₹10,000 virtual starting budget, not a booked account balance.

## Observed provider results

- **Upstox:** authenticated market-status and full-quote requests returned HTTP 200 at
  15:20 IST. The provider reported `NORMAL_OPEN` together with `CAS_LM_START` for CAS-eligible
  securities. Later the exchange response changed to `NORMAL_CLOSE`.
- **WebSocket:** actual 15:20:49–15:21:44 IST capture contained 11 frames and 10 Reliance
  quotes, zero mapping rejections and 74 unknown fields. Last-price changes were zero;
  arriving packets did not prove continuous-market executable liquidity.
- **Groww:** API key/secret configuration is present, but the existing daily-token
  authentication flow returned HTTP **403**. No usable Groww connection or paper service
  is established. No tokens or auth response bodies were retained.
- **Breeze:** relevant credentials are absent in the known project configuration. No
  account request was made. No additional connected paper broker was found in this checkout.

Upstox documents exchange status and CAS status separately in its
[market-status API](https://upstox.com/developer/api-documentation/get-market-status/) and
[status reference](https://upstox.com/developer/api-documentation/appendix/market-status/).
Its [feed documentation](https://upstox.com/developer/api-documentation/v3/get-market-data-feed/)
also explains that auction feeds can carry indicative equilibrium prices. These primary
sources and the official linked protobuf were checked on 4 December. Access working does
not establish data-use permission; the earlier intended-use question remains open.

Raw provider captures and quote/candle snapshots stay in ignored local artifacts or `/tmp`;
they are not included in the source delta. Public qualification evidence contains counts,
hashes and statuses only. The collector's snapshot/log is advisory observation evidence,
not an independently retained or financial execution journal.

## Reproduced execution-boundary defect

The real feed's `marketInfo` includes field 2, `casMarketStatus`, alongside segment
`NORMAL_OPEN`. The old mapper retained the unknown field but still labelled subsequent
quotes `REGULAR`. The official protobuf identifies field 3 as `preOpenSessionStatus` too.
Three regressions reproduced unsafe regular classification before the fix.

Mapper configuration v2 explicitly latches `UNKNOWN` for the mapper lifetime after an
unmodelled MarketInfo field. Later segment-only `NORMAL_OPEN` cannot clear that state.
An extension-only packet also emits an immediate unknown-session event, so cached good
quotes cannot imply continued regular readiness. Unknown raw fields remain preserved.
Replaying the same real capture now yields **10 UNKNOWN-session quotes**.

This is intentionally conservative: it can block non-CAS instruments as well, because
per-instrument eligibility and these status extensions are not fully modelled. A new
mapper is not a substitute for qualification. Full auction/pre-open decoding, per-instrument
eligibility and transition-time validation are still needed before an operating lane can
use these messages. Versioned mapper configuration prevents silent reuse of the previous
bound configuration. No execution rule, threshold or fee schedule was weakened.

## Research and next step

Today's retrieved one-minute candles produce a descriptive ORB-15 range of ₹1,324.00–
₹1,336.70, with the first later close above it in the 10:41 IST bar at ₹1,338.20.
These are retrieved final-vintage observations, assuming unqualified BAR_START semantics.
Historical availability is UNKNOWN; there is no point-in-time backtest, past fill,
profit estimate or confirmation of the proposed strategy. The chart shows its actual
retrieved window rather than inventing newer bars.

The owner's intended product remains an AI-accessible research harness using the existing
data, strategy, risk, sizing, execution and evidence tools. No AI/MCP agent was connected
by this observation session. Preserve its research-only access and deterministic execution
boundaries when implementing that interface.

Next: qualify current auction/pre-open status and instrument eligibility, then implement
intraday execution/daily square-off through the existing harness and bind the approved
operator session. Stop on unmodelled session state, crossed/invalid/stale books, missing
availability or exit evidence, missing operator authority, unknown financial outcomes or
budget failure. No paper order was submitted during this session. See
[qualification evidence](qualification/2026-12-04-live-market-observation/README.md).
