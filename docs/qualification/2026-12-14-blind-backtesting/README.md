# Blind candle replay qualification — 14 December 2026

Checkout HEAD `cf074f936ef21881682c98835290f0191097c6c2`, preserving the dirty
ADR-67–72 work and owner reference intake. The prepared ADR-72 branch/export remain
frozen separately. Add documentation and regression tests only; all runtime modules,
financial policy, dependencies, original artifacts/captures and operator inputs stay intact.
See [contract](../../blind-backtesting.md).

Fourteen new cases cover both public research and pipeline run paths: four paired
future-OHLCV prefix comparisons; four publication/later-book fill cases; six early/unknown
publication refusals. Compare snapshots, candidates and earlier actual fills, including a
fill while a future candle is forming. Assert legitimate divergence when the candle
becomes available. No same-cycle or close-price hindsight fill is accepted.

Initial new cases pass (14); Ruff initially flags two long test lines. Apply formatting
and rerun the wider targeted suite. Python 3.14: **291 passed, seven subtests**, including
the 14 new cases and existing intraday, ORB composition/comparison, source availability,
look-ahead and split/holdout regressions. Python 3.12 independently passes the same
**291 tests/seven subtests** (80.67 seconds; 3.14 takes 14.92 seconds). Root Ruff lint
and format pass (544 inputs). Existing model-cutoff classification is inspected; its
separate AI-specific suite is not rerun.

Deliberately bypass availability in an isolated test process, exposing final OHLCV based
on candle-start timestamps alone. All **four** selected prefix cases fail as expected;
the canary wrapper passes only with that failure count and prefix assertions. Restore
its in-memory method and retain the failure log. This is one deliberately bad variant,
not four distinct production defects. No source file is modified for the canary.

Logs, canary proof, checkpoint and final verification:
`build/blind-backtest-qualification-20261214/`. No new full suite, installed-artifact build,
frontend run or hosted CI is needed/claimed for this test/documentation increment.
Legacy event-time-only replay remains unverified; model knowledge and actual source-clock
qualification remain separate. No paper activation, economic qualification or gate closure.
