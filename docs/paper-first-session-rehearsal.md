# First-session feed and operator rehearsal — 11 December 2026

The bounded engineering rehearsal passes on this Mac. **Actual-feed/operator qualification
is still blocked.** This record separates what the machine can establish from the decisions
and source evidence still needed. It does not activate a paper account or grant authority.
See [readiness report](qualification/2026-12-11-feed-operator-rehearsal/readiness.json) and
[rehearsal results](qualification/2026-12-11-feed-operator-rehearsal/rehearsal-results.json).

## What was located and checked

The owner already selected this Mac, the internal simulated broker, INR 10,000 virtual
capital and intraday research. Preserve those decisions. The runtime observed here is
Darwin arm64, Python 3.14.6, user `yoboxo`, UID 502. This is an observation, not proof of
key custody, ACLs, isolation or operator identity.

Known project recordings were discovered automatically; the owner need not know their
paths. Three `data/live/captures/*.ndjson` recordings contain only transport events. The
remaining chained recording has two frames, one UNKNOWN-session quote, two intentionally
unmapped instrument updates, two embedded candle observations and **zero source book times**.
Embedded OHLC observations cannot become finalized minute bars. The legacy
`indian_market_api_probe/reports/upstox_market_data_v3.ndjson` has eight raw rows but restarts
its frame sequence across appended runs. Refuse to treat it as one continuous capture;
its raw bytes and old reports are preserved. This legacy file has a different hash from
the documented 4 December closing-auction capture; that documented capture was not located
among the known project recording paths. No old evidence is rewritten or silently upgraded.

The 18 stored observer snapshots have no finalization fields and do not supply finalized
minutes either. The proposed parent `/Users/yoboxo/Library/Application Support/NetOS` and its four candidate
roots are absent. There is no configured approved component/public-key/retained-head bundle
in the tracked operator worksheet. No credential file or actual operator private key is inspected, no
provider/account API is called, and no actual roots/keys/grants/accounts are provisioned.

## Source questions checked against current documentation

On 11 December, the official [Upstox V3 feed documentation](https://upstox.com/developer/api-documentation/v3/get-market-data-feed/)
describes `ltt` as last-trade time and `currentTs` as the received/current tick timestamp.
**Inference:** those descriptions do not independently establish the age of the underlying
per-instrument book. The present mapper supplies no book-update timestamp or qualified
basis, so the existing execution gate must continue to refuse it. Fresh packet receipt
must not be substituted for book freshness.

The official [intraday candle V3 documentation](https://upstox.com/developer/api-documentation/v3/get-intra-day-candle-data/)
identifies the candle timestamp as its start time. This resolves that specific REST field
description; it does not establish finalized publication time, revision policy or historical
availability, nor automatically qualify the WebSocket OHLC subtype. No point-in-time
availability or `FinalizedMinuteBar` is invented from final-vintage REST data. CAS/pre-open
and instrument/session/calendar qualification remain required. Intended-use permission is
still unverified; successful credentials would not resolve it.

A concrete clarification request is ready below. Send it through the provider's own support
channel only when the owner chooses; no message has been sent by this work:

> We are preparing a private internal paper-trading rehearsal, with no real orders or
> customer-account execution. Does our entitlement permit local quote/depth capture,
> replay and private research? Which V3 field or documented contract establishes the
> source update time/age of each instrument's depth book, separately from tick receipt
> and last-trade time? What are the one-minute candle finalization/publication and
> revision guarantees, and how can a consumer establish these prospectively? How should
> CAS/pre-open status, instrument eligibility and partial/reconnected updates be handled
> without assuming continuous-market executable liquidity?

## Concrete operator review packet

These are the existing research proposals, **not newly approved operating settings**:

| Item | Confirmed choice or existing proposal | Status |
|---|---|---|
| Host and broker | This Mac; NetOS internal simulated broker | Owner confirmed |
| Initial virtual capital | INR 10,000 | Owner confirmed |
| Holding period | Intraday research | Owner confirmed |
| Instrument and execution tick | Diagnostic recordings use Reliance; actual instrument/master/tick not selected | Open |
| Position notional | INR 5,000 maximum | Proposed only |
| Modeled trade loss / reserve | INR 100 / INR 200 | Proposed only |
| Entries and target | One entry/session; 2 times range-low risk | Proposed only |
| Daily loss / drawdown review | INR 200 / INR 500 | Proposed only; actual risk configuration absent |
| Stress and sensitivity | 10 bps/side; compare 0, 5, 10, 25 | Proposed only |
| Final signal / liquidation / flat | 11:00 / 15:15 / 15:20 India time | Proposed only; date/calendar/cutoff must be explicit |
| Fee policy | Existing verified-schedule name is a feasibility reference | Actual policy approval open |
| Candidate storage | Application Support/NetOS: controls, account-registry, ledger, monitor-receipts | Not provisioned |

The machine-readable report retains the proposed values without approving them. It excludes
already confirmed capital from the missing-input list. The 33 remaining null fields are
grouped work, not a request for 33 answers: source/instrument evidence; concrete approved
risk/sizing/fee/session and operating bounds; operator identity/public key/roots; and
independent retained minima, key custody, isolation/permissions and rollback policy.
Do not use synthetic test timeouts, quotas or grants as operating defaults.

After source evidence and actual component choices are established, construct the concrete
components, derive their hashes, provision/sign fresh controls and account mapping outside
runtime, retain independent heads, then run the existing
[`assess_operator_preflight`](paper-operator-preflight.md) against those actual roots.
A passing diagnostic or local preflight still does not grant execution. No arbitrary
component-import loader or automatic approval path is introduced.

## Rehearsal performed

Run the existing full captured ORB execution policy with INR 10,000 in fresh TEST-ONLY
roots. Use synthetic finalized bars and books, signed test authority/account mapping,
real independent deny-only process monitor, operating reserves/budgets and the public
`PaperDispatcher`. The session clock is injected; OS budget duration and monitor are real.
This tests composition on the current host, not a physical market-day operating session.

Two entries of four shares at INR 102 then 103 reduce the recorded ceiling from **31 to
24 total shares**. The three scenarios preserve exact accounting and independent receipts:

| Scenario | Started actions | Daily-flat result | Residual shares | Local fence to confirmed cancellation |
|---|---:|---|---:|---:|
| Target then later-book exit | 42 | Flat | 0 | 0.0644 seconds |
| Stop then partial later-book exit | 42 | Nonflat | 6 | 0.0902 seconds |
| Operator STOP after trigger | 39 | Nonflat | 8 | 0.0753 seconds |

The automatic trigger decision counts against the operating budget. A new exit cannot fill
on its triggering book. STOP cancels remaining orders and preserves shares. All three
scenarios reconstruct the account/risk/bracket history in a fresh Python process, preserve
all ledger/control/account/monitor bytes during inspection and refuse used-session
reopening. These short synthetic timings do not establish full-day capacity, tail latency,
market-data rights, source freshness or an actual operator session. Actual loss can exceed
the modeled budget across gaps or failed exits.

## Repeat the diagnostic and tests

```sh
.venv/bin/python -m tools.paper_rehearsal_readiness \
  --project-root /Users/yoboxo/Developer/NetOS \
  --instrument-key 'NSE_EQ|INE002A01018' --instrument-id RELIANCE \
  --output /tmp/netos-new-rehearsal-readiness.json
# Exit 2 means blocked, as designed. Existing reports are never overwritten.
.venv/bin/python -m pytest -q tests/remediation/test_paper_rehearsal_readiness.py \
  tests/remediation/test_orb_operator_rehearsal.py
```

The checkout-only diagnostic reads bounded regular files, verifies chained captures or
refuses ambiguous legacy ordering, ignores legacy decoded summaries, remaps raw bytes with
the real mapper and emits counts/hashes only. It rejects symlinks/oversize input and changed
inputs; it never creates operator roots, reads credentials, signs or starts a session.
`execution_allowed`, `actual_feed_qualified`, `operating_lane_qualified` and actual-session
fields remain false. It is an inventory report, not a source-qualification credential.

The smallest next useful experiment is a permitted regular-market prospective capture of
finalized minutes plus books with established timestamp/finalization semantics and pinned
instrument/session metadata, followed by actual bound operator preflight/rehearsal. Establish
source permission/semantics before using credentials for that experiment. Stop on unknown
source/session/book age/finalization/authority, insufficient headroom or risk refusal,
uncertain accounting, duplicate effects, late/unconfirmed cancellation or missed flatness.
Preserve positions and evidence; never fabricate an exit or reopen a used root.
