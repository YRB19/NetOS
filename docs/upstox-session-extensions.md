# Upstox session-extension decoding — 5 December 2026

Status: implemented decoding and deny-only engineering checks. **No execution qualification.**
This extends the original mapper and feed pipeline; it creates no new frontend or broker.

## Source contract

Checked the official [V3 feed documentation](https://upstox.com/developer/api-documentation/v3/get-market-data-feed/),
[market-status appendix](https://upstox.com/developer/api-documentation/appendix/market-status/)
and linked [Protobuf schema](https://assets.upstox.com/feed/market-data-feed/v3/MarketDataFeed.proto)
on 5 December 2026. The public proto download is 2,259 bytes, SHA-256
`3e1c939dce2c83a3fef91405c5ca268dfa089aae973319f56685f12a5afcf612`.
The browser fetch of the proto failed; an unauthenticated HTTPS download succeeded.
No provider credentials or market/account APIs are used by this batch.

MarketInfo fields 2 and 3 are maps to StatusInfo, containing the raw status string and
updatedTime in milliseconds. They are distinct from field 1 segmentStatus. LTPC field 5
is a wrapped indicative price; MarketFullFeed fields 11–16 carry indicative/reference
price, indicative quantities, signed imbalances and the provider eligibility flag.
Proto3 omission of casEligible cannot distinguish omitted false from unavailable data;
the decoder preserves absence and does not infer eligibility or non-eligibility.

## Implemented boundary

The strict decoder checks known wire types before recursion or conversion. It rejects
duplicate singular fields, duplicate map keys and duplicate key/value fields inside an
entry: later fields must not erase an earlier auction marker. This deliberately refuses
some otherwise mergeable Protobuf encodings, recording rejection rather than interpreting
ambiguous updates optimistically. It retains
unknown nested fields and unknown map-entry fields with their raw bytes and map context.
Malformed known fields yield a DECODE_ERROR rejection and an immediate UNKNOWN session
event, invalidating previously cached regular quotes. The denial survives later updates.

SessionStatusEvent now carries a neutral status_kind (SEGMENT, CLOSING_AUCTION, PRE_OPEN)
and nullable provider_updated_at. The raw provider label, raw capture reference and receipt
time remain separate. Unknown labels are retained, not normalized to NORMAL_OPEN. Missing
or invalid provider timestamps remain None; receive time never substitutes for them.

Configuration v3 retains v2's lifetime UNKNOWN fence for all known or unknown session
extensions. Indicative-price or auction-quantity fields also latch denial if they arrive
before MarketInfo. Provider eligibility alone cannot clear that fence. No eligibility
assertion, absent map, later segment-only NORMAL_OPEN, partial update or reconnect grants
regular permission after the fence. Existing unextended segment-only behavior is retained;
it is not new evidence of an operating-qualified lane. Denial may cover non-CAS securities.

The original FeedPipeline forwards connection changes to stateful mappers via an optional
transport hook. Upstox discards the previous connection's segment status, so quotes arriving
before a new status are UNKNOWN. Reconnect preserves the lifetime denial fence. Fresh-process
reconstruction replays the same transport/frame sequence. The changed mapper configuration
must be bound afresh; do not relabel or migrate old feed journals as configuration v3.

Indicative prices are decoded separately and never replace the last-traded price. No
auction matching, calendar, market-status freshness policy, CAS membership, continuous
book qualification, intraday executor or automatic reset is added by this batch.

## Evidence and next experiment

The 4 December private capture is remapped offline through the existing FeedPipeline:
11 frames, 10 quotes, no rejections. Previously 74 unknown fields are now decoded (zero
remaining unknowns in this capture). All ten quotes remain UNKNOWN; no order is emitted.
The capture is not copied into source delivery. This is actual-feed decoding evidence,
not a complete active regular-market or session-transition qualification.

The regression suite covers raw status/time retention, malformed wire types, unknown
map/nested fields, indicative-price separation, missing eligibility, partial fields,
cached-quote invalidation and reconnect ordering. Initial new tests reproduced 28 failures
with three passing controls before the fix. Final counts are in the dated qualification report.
Three additional regressions reproduce same-frame duplicate-field erasure before that
fix. An in-progress full test run was stopped to include these cases in the final run.

Next: qualify the existing harness's opt-in intraday execution contract with explicit
availability before entry, subsequent-price repricing/resizing, adverse gap and ambiguous
bar exits, partial fills, fee-inclusive budgets and daily square-off. Keep the default
INTRADAY refusal until the actual public run path satisfies those tests. Independently
qualify provider eligibility, timestamp/finalization, calendar and status transitions
before considering release of the deny-only session policy. Stop on unknown authority,
source availability, session, book age or exit/account state. No risk limits are approved
or changed by this decoding work.

Concrete integration points: `research/harness/config.py` currently rejects every
non-DELIVERY run; `research/harness/runner.py` settles NEXT_BAR_OPEN orders and explicitly
uses DELIVERY costs. `simulation/runner.py` overrides the public run path in PipelineHarness.
Removing the enum guard alone would therefore misstate execution and fee semantics.
The intraday acceptance batch must exercise both public harnesses and version the execution
assumption/identity while retaining existing delivery behavior and historical artifact bytes.
