# Intraday execution verification — 6 December 2026

Evidence: **synthetic offline engineering only** through the existing public
`ResearchHarness` and `PipelineHarness`, plus a last-share broker refusal regression.
No market/account API, actual operator grant, paper order or profitability result.

Starting and verification checkout: `b310e8e907169320b2d552d60a0e51d01bdb8586`. Snapshot
25 existing dirty/untracked files; preserve unrelated starting sources, the original
frontend entry/style, 66 original stored artifacts and earlier qualification records.
No git commit/push, dependency change, fee schedule or approved risk/authority change.

The initial public-path regression module reproduces **10 failures and one passing control**
before implementation. Expanded coverage exercises entry gaps, partial entry cancellation,
observed-book stop/target gaps, replayed liquidity, stale/unknown/malformed evidence,
participation, adverse tick rounding, shared cumulative intraday costs, pipeline kill
switch/order-rate handling, identity, future-quote prefix invariance and single-session/
instrument refusal. Two compatibility checks catch altered legacy config hashes and an
incompatible delivery broker call; both are corrected. A further mark-age regression fails
before switching from receipt age to book age. A last-share fee-budget regression fails
before preventing zero-quantity accrual; refusal leaves cash, positions and liquidity intact.
Fixture corrections are recorded in verification.json rather than claimed as production fixes.

Final focused checks: **186 passed / 7.23 seconds**.
New intraday module: **65 cases**. Final full configured suite:
**2,392 passed + 115 subtests / 339.67 seconds**.
One superseded full attempt was interrupted after the budget regression and is not counted
as passed. Frontend: **47 passed**. Import isolation: **zero violations**. Existing mypy
scope: **46 files pass**. New module/test and observer pass scoped Ruff lint/format;
modified legacy sources retain existing lint debt, with zero findings on added source
lines. Global lint/format, clean-wheel and Python 3.12 checks are not rerun or gained.

This qualifies the exercised one-instrument, one-session, explicitly configured offline
execution model. Top-book quotes are declared inputs, not proof of provider timestamp,
calendar, session, source or rights trust. No OHLC-only path is accepted as executable
liquidity; unobserved events between quotes are not inferred. The generic percentage
bracket is not ORB-15's range-low stop. Accepted-order TTL needs separate qualification.
The actual Upstox UNKNOWN fence and all default policy boundaries remain in force.

The governed internal-paper composition, operator provisioning/retention, actual-feed
qualification, ORB-15 strategy adapter, AI/MCP connection and operating/economic evidence
remain open. The audit is incomplete. Source hashes, command counts, preservation and
limitations are in [verification.json](verification.json). Contract and next experiment:
[intraday execution](../../intraday-execution.md).
