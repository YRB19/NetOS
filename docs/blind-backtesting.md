# Blind backtesting contract — 14 December 2026

Owner requirement: inspiration additions must support the original NetOS research and
paper-trading target. A strategy deciding during an unfinished candle must not know that
candle's final close. This is a causal replay requirement, also called avoiding look-ahead
bias. Keep AI-assisted research separate from deterministic risk/sizing/execution and
keep the first qualified private paper session as the immediate objective.

## What a decision can see

At simulated decision time `t`, supply only observations actually available by `t`.
For the selected intraday path, full OHLCV also requires candle completion: a minute
labelled by its start cannot expose its eventual high, low, close or final volume at
that start. Completion and delivery are separate: a finished but unpublished candle is
still unavailable. Later corrections become visible only at their recorded availability.
Do not infer publication/completion from a CSV row label or pipeline ingestion timestamp.

For example, the 10:00–10:01 candle has an unknown final close at 10:00:30. A decision
then may use earlier available candles. If the completed candle arrives at 10:01:02,
its close may influence a decision from 10:01:02 onward. That decision fills only at a
strictly later eligible recorded book, at its actual modeled bid/ask and costs. It cannot
retroactively fill at the now-known close or at an earlier open. Intrabar strategies
need appropriately timestamped ticks/partial observations; final OHLCV cannot establish
the order of intrabar events or manufacture an executable price path.

## Existing implementation and new checks

[Intraday replay](../research/harness/intraday.py) already requires explicit availability,
rejects full bars published before their declared completion, and resolves the visible
ledger at each decision. [ResearchHarness](../research/harness/runner.py) and
[PipelineHarness](../simulation/runner.py) both use this replay. Pending orders settle
before the current cycle's new decisions, using eligible later books. The existing
execution policy and risk/fee settings remain unchanged; no new runtime defect is
claimed from this check.

The new [blind replay regressions](../tests/remediation/test_blind_intraday_replay.py)
exercise both public run paths. Compare two histories that are identical until a forming
candle eventually closes at 90 versus 150, changing its high/low and final volume too.
Before completion/publication, require identical feature values, snapshot identities,
candidate decisions and earlier fills. Include an actual fill while that candle is
forming. At the real publication boundary the outcomes may legitimately diverge.
Test immediate and five-second-delayed publication, a close-dependent decision followed
by a strictly later book fill, and early/unknown-publication refusal before strategy use.

An in-memory deliberate replacement of availability gating with event-time-only gating
makes all four prefix-invariance cases fail. Restore the method in the disposable test
process; no production source is edited for this canary. It proves these regressions
notice the specific candle-open timestamp leak that a simple `timestamp <= t` check misses.
See [dated qualification](qualification/2026-12-14-blind-backtesting/README.md).

## Qualification limits

Legacy non-intraday replay without an availability ledger still checks event timestamps
and reports `UNVERIFIABLE` with `clean_point_in_time_claim: false`. It is not certified
by these intraday tests and cannot supply qualified first-session evidence. No unknown
candle clock is silently converted into an approved availability time.

Chronological replay also does not establish that a model was trained without future
knowledge. Keep training/calibration and parameter selection before the declared test
period; freeze the strategy, model version and protocol, and retain all attempted trials.
A pretrained model may already know historical outcomes; existing model-cutoff/holdout
checks and prospective paper evidence remain separate requirements. This change connects
no AI/MCP strategy or model to execution and claims no model-contamination clearance.

These are synthetic infrastructure checks, not permitted market-source qualification,
operator approval, operating evidence or profitable results. The next useful experiment
is a permitted, clock-qualified session replay with its settings fixed before reviewing
outcomes. Stop on unavailable/ambiguous completion clocks, changed earlier decision
prefixes, earlier/same-cycle fills, inconsistent accounting or unconfirmed flatness.
