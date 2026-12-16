# Clock-qualified session replay attempt — 14 December 2026

Baseline HEAD `cf074f936ef21881682c98835290f0191097c6c2`, preserving dirty ADR-67–72,
blind-replay tests and reference intake. **Actual source replay is blocked before
execution.** A separate manufactured reference session passes; it does not qualify the
retained actual market recordings. See [summary](summary.json).

## Owner permission update

During this attempt, the owner explicitly confirms that Upstox account terms or a provider
reply permit capture, retention and replay of quotes/depth for private research and paper
trading. Persist the narrow [owner confirmation](../../private-data-use-confirmation.json).
Its basis is OWNER_CONFIRMED_TERMS_OR_PROVIDER_REPLY; the underlying document has not been
reviewed here. This is not inferred from credentials and does not approve redistribution,
live orders, strategy/risk settings or operator account activation. Do not request this
same confirmation again unless its scope changes or contradictory evidence appears.

The read-only readiness diagnostic consumes that bounded, hashed record. Missing records
stay UNKNOWN; malformed records, expanded scope, execution-authority claims, symlinks and
mid-inspection changes are refused. Clear only the pending permission-status reason.
Actual feed/operator/operating/execution flags remain false. Its earlier report from before
the owner's answer remains immutable evidence of the then-recorded status.

## Actual recording result

All five known raw captures have identical hashes to 11 December. Three chained files
contain only transport events. The fourth has two frames, one UNKNOWN-session quote, two
embedded candle observations, no source book times and no qualified finalized minutes.
The appended legacy probe recording still fails sequence/time monotonicity. Refuse to
split/reorder it silently, invent clocks or treat its decoded summaries as execution data.
There are still 33 absent operator inputs and four absent candidate storage roots.
No credentials are read and no authenticated provider/account API is called.

Recheck official documentation on 14 December:

- [Upstox V3 feed](https://upstox.com/developer/api-documentation/v3/get-market-data-feed/)
  describes `ltt` as last-trade time and `currentTs` as tick receipt/current tick time.
  Inference: those descriptions do not establish the age of each instrument's depth book.
- [Intraday V3 candles](https://upstox.com/developer/api-documentation/v3/get-intra-day-candle-data/)
  describes the candle timestamp as its start. Inference: this alone does not establish
  finalization, first publication or revision availability.

Public documentation is fetched; no logged-in market-data API is accessed. Owner permission
is now confirmed, while clock semantics and a prospective qualifying recording remain
separate missing evidence. Existing raw mapper output stays ineligible for execution.

## Separate reference replay

Freeze all four canonical inputs and the existing synthetic configuration before execution,
using the existing ORB-15 fixture, INR 10,000 virtual capital and current cost/risk policies.
Add a minute starting at second 960, finishing/becoming available at second 1020, whose
future outcome differs between the paired inputs (close 50 versus 150, with changed OHLCV).
All input provenance remains explicitly SYNTHETIC_DECLARED/SYNTHETIC; no actual recording
is relabelled. Settings are disposable fixtures, not owner-approved session configuration.

Run the existing canonical comparison CLI on both valid inputs: both complete, retaining
three arm artifacts each. Also run three arms through both public research and pipeline
harnesses for each input: **12 completed runs**, all flat. Check every fill is later than
its decision, matches an eligible recorded book and has a valid visible bar prefix.
Across the six arm/harness comparisons, changed future candle outcomes cannot rewrite
pre-publication fill/snapshot/candidate prefixes. Trading arms decide at second **962**
and fill at **963**, before the changed candle becomes visible at **1020**.

Two additional CLI inputs deliberately publish a candle too early or omit a source book
clock. Both refuse with exit 2, retain failed/incomplete results and suppress comparisons.
The successful CLI runs exit 0, but all reports still say NOT_ESTABLISHED data qualification,
false execution/operating authority and false profitability. No actual paper account exists.
Do not interpret manufactured P&L or these short clocks as market/operating performance.

## Verification and retained evidence

Both locked Python 3.12 and 3.14 pass **63 focused tests**, including 20 readiness cases,
14 blind-candle cases and 29 paired-comparison cases. The readiness changes add ten cases
for owner permission/status, refusal and stability. Root Ruff lint/format pass; architecture,
whitespace, source/history scan and final preservation proof are recorded in ignored evidence.
No full suite, wheel/sdist rebuild, frontend rerun or hosted execution is claimed.

Local evidence: `build/clock-replay-qualification-20261214/`, including frozen input hashes,
CLI reports/run artifacts, per-fill timing receipts, reference refusal cases and actual
readiness before/after owner confirmation. Preserve all 68 original artifacts, five raw
captures, earlier qualification records, original index and frozen ADR-72 branch/export.

## Next actual experiment and stop criteria

Ask Upstox the two remaining clock questions in the updated
[first-session packet](../../paper-first-session-rehearsal.md). No message has been sent.
Once those semantics are established, capture a permitted regular-market session with
pinned instrument/calendar, completed-minute publication/revisions and evidenced book
freshness. Bind the approved actual operator configuration before an intended-host rehearsal.
Stop on unknown/ambiguous clocks, premature candle visibility, replayed liquidity, risk
refusal, inconsistent accounting or uncertain flatness. Do not substitute receipt time,
relax freshness policy, invent approvals or force an exit to make the session pass.
