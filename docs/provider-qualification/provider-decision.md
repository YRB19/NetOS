# Provider decision matrix and use-rights review (Slice 13A)

**Current private-paper update — 14 December 2026:** The owner confirms Upstox
quote/depth capture, retention and replay permission for private research and paper trading
in the [narrow confirmation record](../private-data-use-confirmation.json). The underlying
terms/reply have not been independently reviewed. This supersedes the original pending
status below only for that scope; broader rights are not established. Upstox remains
provisional: source book-clock/candle-finalization evidence and a qualified regular session
are missing. The [two current clarification questions](../paper-first-session-rehearsal.md#current-update--14-december-2026)
concern clock semantics, not re-approval of confirmed capture/replay permission. No provider
message has been sent. The original Slice 13A matrix/request below remains dated history.

| Provider | Decision | Why |
|---|---|---|
| Upstox | **Provisional primary** (not operational) | REST 12/12 OK; V3 WebSocket authorized/connected/after-hours payload decoded; free read-only token |
| Groww | **Not qualified** | token OK, every data call HTTP 403, cause unresolved |
| ICICI Breeze | **Pending** | account verification pending, nothing tested |

Not decided by this slice: final provider; second independent source (not required for the first prototype); anything about
orders - the provider only supplies observations. Upstox remains provisional until (a) an active-session capture is reviewed
and (b) rights in the table below are confirmed in writing.

## Intended use (exact)
Private, single-user; read-only data; AI-assisted analysis; signals; deterministic risk/sizing; NetOS internal simulated broker with
virtual capital; private storage of decisions/fills/evaluations; private local dashboard. Not: real orders via the provider,
exchange orders, public redistribution, a data service, resale.

## Use-rights table (Upstox)
Legend: ESTABLISHED / UNCLEAR / CONFIRMATION REQUESTED (to be sent; **none has been sent by this slice**) / PROHIBITED / N/A.

| Intended use | Status | Basis |
|---|---|---|
| Analytics Token available without a paid subscription | ESTABLISHED | official Analytics Token page: free |
| Read-only market data via REST and WebSocket | ESTABLISHED | official: token supports these APIs |
| AI/algorithmic analysis of the data | UNCLEAR - confirmation to be requested | only community staff replies (Tier D) saying analysis is permitted; no retrieved official clause |
| Local raw-data retention / private storage | UNCLEAR - confirmation to be requested | no official retention clause retrieved |
| Retaining derived signals and simulated trade records | UNCLEAR - confirmation to be requested | community staff reply allows derived analytics (Tier D) |
| Private local dashboard display | UNCLEAR - confirmation to be requested | NSE end-user terms restrict redistribution except limited extracts; non-display/display status unclear |
| Internal virtual-money paper trading | UNCLEAR - confirmation to be requested | not addressed in retrieved material |
| Exchange data-use / non-display licensing | UNCLEAR | NSE Data usage policy exists; applicability to this API user not determined |
| Public redistribution / resale | PROHIBITED (also out of scope) | NSE terms; not intended |
| Order placement via provider | N/A | Analytics Token cannot place orders; NetOS will not |

Official Terms of Use / API terms pages for Upstox, Groww and ICICI were **not retrieved** in this slice. Groww and ICICI rows:
UNCLEAR, no confirmation requested (provider not qualified/not tested). No legal approval is claimed.

Suggested wording for the written request to Upstox API support: "For a private, single-user research system using an Analytics
Token (free tier) we intend to (1) consume Market Data Feed V3 and REST quotes, (2) process them with automated/AI analysis,
(3) store raw data and derived signals locally, (4) show them on a private local dashboard, (5) run virtual paper trading, never
sending orders to Upstox or an exchange and never redistributing data. Please confirm in writing which of these are permitted
and any exchange non-display/derived-data conditions."
