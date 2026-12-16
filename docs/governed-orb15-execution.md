# Governed ORB-15 entry caps and bracket execution — ADR-65

**14 December extension (ADR-73):** [Explicit daily loss](daily-loss-stop.md) adds a signed
INR limit, initial-cash/fee-inclusive bid observation, latched entry cancellation and
ordinary later-book exits. It must be explicitly bound; legacy execution policies without
the option do not enforce the owner's selected INR 200 stop. Actual feed/operator
qualification remains open. The original dated entry/bracket contract below is retained.

11 December 2026 (work begun 10 December). This is synthetic component qualification of the existing internal-paper
path. Construct the existing `CapturedOrb15Policy` with **explicit `execution=True`** to bind
`captured-orb15-governed-execution-v1`. The default `False` retains ADR-64 signal-only
semantics. Bind/sign all concrete components before startup; changed implementation sources
require new operator-owned artifacts. Existing journals and grants are not migrated.

## Entry contract

The existing captured finalized minutes and frozen screen still derive the signal, and
ordinary risk/sizing still supplies every accepted executable quantity. The full policy
adds only a per-book reduce-only envelope. Require explicit whole-paise plan ticks, depth
liquidity with no LTP fallback and sizing stress no lower than actual fill slippage.

Before each EXECUTE, derive a total-share ceiling using the accepted request, actual booked
entry quantity/turnover/cumulative fees, current cash, frozen tick-rounded range-low stop,
plan reserve/exposure/loss budgets and the worst displayed ask after actual adverse slippage
and tick rounding. Test the complete remaining accepted-order scenario independently of
current displayed quantity; liquidity/participation separately bound the actual fill. Keep
the minimum of all previous ceilings for that entry. A cheaper later book cannot expand it.
Worst-depth pricing is deliberately conservative and can leave unused feasible capacity.

For quantity q and cumulative entry turnover V, the modeled stop loss is V minus q times
the stressed stop price, plus cumulative actual-schedule BUY fees and hypothetical SELL
fees at that stressed stop. Require this loss within budget, post-fill cash above reserve,
and both V and q times the adverse entry price within the plan gross cap. The target is
weighted actual entry plus the declared risk multiple, floored to tick; require positive
stressed stop, stop below entry and target above entry. A one-share infeasibility stops
entry conservatively. Actual BUYs round up and SELLs down to the plan tick. Independently
check the final actual fill before booking. Hypothetical liquidation fees never debit cash.

Record the envelope in the existing feed EXECUTE and broker TICK journals. The generic fill
engine knows no ORB strategy and cannot increase the signed request. A zero-feasible order
is rejected; a partly filled remainder is cancelled when its ceiling is reached. Retain the
actual booked shares and per-order cumulative fee policy.

## Trigger and exit contract

Rebuild actual filled BUY quantity and weighted entry at each captured PROCESS broker-prefix
boundary. Use valid captured quote/depth observations and their original processing times;
ordinary OHLC/LTP cannot trigger. Books must match the pinned instrument/source/venue;
foreign books cannot trigger or execute. Ignore duplicate identities and regressing book times;
conflicting aliases deny reconstruction. Only an eligible ordered book available strictly
after the latest entry fill can trigger. The first positive executable bid at/below the
frozen range-low stop or at/above the current weighted-entry target latches. A trigger is
not a fill. It remains latched across later rebound or partial exits.

Cancel pending BUY remainders before deriving exit candidates. Reuse existing zero-allocation
SELL candidates, ordinary risk/sizing/quantity/rate checks and counted dispatcher decisions.
A newly submitted exit cannot fill on its triggering book; an independently eligible later
book must supply actual bid liquidity. Keep adverse prices, actual partial fees and STOP.
Repeated idle pulses with unchanged evidence do not consume another decision. A submitted
BUY prevents re-entry even after cancellation or exit. The original daily liquidation and
flat deadline still apply and report exact residual positions when exits fail.

Scenario sizing does **not** guarantee realized maximum loss: a gap, no bid, missing source,
authority/rate veto, partial execution or deadline can leave losses beyond the model and
positions unclosed. Never invent an exit at the stop/target price or call cancellation flat.

## Recovery and limits

Fresh read-only inspection replays broker/accounting/feed/risk histories; recompute each
entry envelope from the original pre-fill state and previous recorded ceilings. Rebuild
brackets/triggers from captured quotes and actual fill prefixes, and verify derived
candidates and entry cancellation. Return immutable execution-state evidence with reopening
false. Retained independent heads, operator ownership and actual host isolation remain
requirements. Source fingerprints do not protect against hostile code in the same process.

See [dated qualification](qualification/2026-12-11-governed-orb-execution/README.md) for commands,
failures, preservation and unperformed checks. Prior economic/research reports are unchanged.
No actual provider/account/credential operation, financial default, project dependency
installation, actual session, profitability result, strategy promotion or AI/MCP connection
is gained.

The smallest next useful experiment is an intended-host first-session rehearsal with
permitted qualified finalized bars and timestamped books, pinned instrument/tick/session
metadata, approved operator risk/sizing/fee/operating inputs, independent receipt retention
and operator-owned controls. Exercise an adverse partial entry, a trigger with a missing
bid, STOP, daily flat/nonflat observation and fresh-process inspection. Stop on unknown or
ambiguous source/time/authority, refusal of risk/budget/headroom, uncertain accounting or
missed flatness. Preserve actual positions/evidence; never reopen a used execution root.
