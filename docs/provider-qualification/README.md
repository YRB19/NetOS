# Provider qualification framework (Slice 13A)

Evidence date: 12 November 2026. Scope: Indian-equities **read-only market data** for NetOS. No provider is asked to place
orders; execution is NetOS's own simulated broker (Slice 13C). Nothing here is legal approval or an operational claim.

## Rule: no single Boolean
Every provider is described by separate dimensions. "Token generation worked" never implies "market data is usable"; technical
readiness never implies use-rights readiness. Machine-readable records: `records/*.json`. Status logic:
`indian_market_api_probe/qualification.py` (tested).

| # | Dimension | Possible states | Evidence required to enter the state |
|---|---|---|---|
| 1 | authentication | `NOT_TESTED`, `MISSING_CREDENTIALS`, `ACCOUNT_VERIFICATION_PENDING`, `AUTHENTICATION_FAILED`, `AUTHENTICATION_OK` | an auth/token call (or, for token-only providers, any authenticated call) returned success |
| 2 | instrument discovery | `NOT_TESTED`, `INSTRUMENT_RESOLUTION_FAILED`, `INSTRUMENT_RESOLUTION_OK` | every requested symbol resolved to an exact exchange-qualified key |
| 3 | REST market data | `NOT_TESTED`, `REST_DATA_BLOCKED`, `REST_DATA_PARTIAL`, `REST_DATA_OK` | all / some / none of the tested REST data calls succeeded |
| 4 | WebSocket authorization | `NOT_TESTED`, `WEBSOCKET_AUTH_FAILED`, `WEBSOCKET_AUTH_OK` | authorize endpoint result |
| 5 | WebSocket connection | `NOT_TESTED`, `WEBSOCKET_FAILED`, `WEBSOCKET_CONNECTED` | socket opened and subscription sent |
| 6 | payload delivery | `WEBSOCKET_CONNECTED_NO_PAYLOAD`, `FEED_PAYLOAD_OBSERVED_SESSION_UNKNOWN`, `AFTER_HOURS_FEED_PAYLOAD_OBSERVED`, `ACTIVE_SESSION_DATA_OBSERVED` | decoded market-data frames plus the market-info segment status seen on the same feed |
| 7 | active-session quality | `ACTIVE_SESSION_QUALITY_PENDING` -> `ACTIVE_SESSION_STREAM_VERIFIED` | **operator review** of an active-session capture (see below). Never set automatically. |
| 8 | use rights | `USE_RIGHTS_PENDING` -> `USE_RIGHTS_CONFIRMED` | written provider confirmation of the exact intended use (see `provider-decision.md`) |
| overall | `NOT_QUALIFIED`, `PROVISIONAL_CANDIDATE`, `PROVISIONAL_PRIMARY_CANDIDATE`, `QUALIFIED_FOR_PRIVATE_PAPER_RESEARCH` | the last needs dimension 7 verified **and** dimension 8 confirmed **and** REST OK |

Further dimensions tracked in the provider records, not yet automatable: timestamp quality, depth quality, historical-data
availability, instrument/exchange coverage, rate and instrument limits, reconnection behaviour, cost, data-use terms, private
storage/retention, AI/algorithmic processing, internal virtual paper trading, private dashboard display.

`ACTIVE_SESSION_DATA_OBSERVED` only says frames were received while NSE_EQ was `NORMAL_OPEN` with >= 2 distinct feed timestamps.
It is an observation, not a quality verdict. **No freshness/latency threshold is set by this slice.** Candidate thresholds for
13B (configurable, to be validated, not approved): stale if no frame for an instrument for a multiple of its observed median
interval; hard-stale after a configurable absolute ceiling; both chosen only after the active-session capture.

## Evidence classes used here
Operator probe report (Tier B, reproducible, supplied by operator); official provider documentation retrieved by search
(Tier B/C as noted); community-forum replies including staff (Tier D, informal, non-binding); third-party SDK/wiki text (Tier D).
