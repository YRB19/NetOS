# Daily-loss stop qualification — 14 December 2026

Baseline HEAD: `cf074f936ef21881682c98835290f0191097c6c2`, plus preserved dirty remediation
and this increment. No commit, push, PR or actual paper activation. The frozen ADR-72
branch and export are independent and unchanged.

## Scope

Implement [ADR-73](../../daily-loss-stop.md) through the existing captured ORB session,
dispatcher, account receipts and risk-memory/decision reconstruction. The owner selected
INR 200 for the INR 10,000 virtual account; no executable planning-file loader or grant
is added. The signed option remains explicit. Original unconfigured policies gain no
claim to this daily-loss contract.

The stop observes cash net of actual fees plus a current adverse bid mark less an unbooked
standalone exit-fee estimate. It latches at the threshold, cancels entry remainders and
uses ordinary risk/sizing-derived later-book exits. Partial/no exits remain nonflat;
STOP and all other risk/operating gates remain authoritative. No loss cap is guaranteed.

## Verification

Final code: Python 3.14.6 full configured suite **2,683 passed, 115 subtests passed**;
seven packaging cases skip in that ordinary run and **all seven pass separately** against
a fresh locked-runtime wheel installation. Build the wheel from the new sdist, check exact
application bytes/package membership and import origins outside the checkout, exercise the
read-only console and verify dependency closure. Python 3.12.13 passes **102 regressions**
across daily loss, full operator rehearsal, governed ORB execution and risk memory. Root
Ruff lint/format, architecture and the 91-file typing scope pass. No new frontend or hosted
run is claimed. Machine-readable [summary](summary.json); local logs and TEST-ONLY roots:
`build/daily-loss-qualification-20261214/`.

The 28 new synthetic cases cover exact 199.99/200/200.01 observations, invalid limits, actual
fee-inclusive fills, cancellation and later-book/partial exits, rebound/duplicate latching,
INR 10,000 gap accounting, unusable books, STOP, changed/omitted limits, failed risk commits,
fresh-process read-only recovery and re-chained observation tampering. An additional full
INR 10,000 TEST-ONLY scenario includes signed account/control roots, an independent process
monitor, operating bounds and truthful nonflat closeout. No actual operator keys are used.
Both supported-version regressions retain the daily latch and six residual shares after
the new supervised scenario's partial exit, with 42 counted operating actions. A stop
does not manufacture flatness or bypass risk/STOP. Earlier three supervision scenarios
remain covered; their original 11 December artifacts are unchanged.

Initial attempts exposed the missing account-action allowlist entry for daily cancellation;
add that bounded action and verify it cancels only pending BUYs under a derived halt.
Correct the synthetic missing-clock/Decimal fixtures and strengthen changed-limit probes
to keep strategy/policy internally coherent before testing refusal of the old binding.
Retain unsuccessful attempt logs; final qualification uses the corrected code/cases.

## Preservation and limits

The local checkpoint pins source, original index, all 68 original artifacts and five raw
captures, plus the frozen ADR-72 source handoff. No prior evidence is migrated, normalized,
re-signed or overwritten. New artifacts and TEST-ONLY roots stay in the ignored build tree;
the root credential file is not read, hashed, copied or used for authentication.

Market books/finalized minutes still lack source-clock qualification, and actual operator
components, roots, key custody, retained heads and intended-host rehearsal are unfinished.
Owner permission/selected risk choices do not provide those missing facts. Hosted CI,
credential rotation and economic qualification remain open. No profitability, paid-service
rights or actual operating qualification follows from these synthetic cases.

Next: bind remaining instrument/fee/session/operating inputs, then rehearse the actual
operator composition against permitted clock-qualified source evidence. Stop on ambiguous
clocks/authority, incomplete accounting/evidence, risk refusal or uncertain residual positions.
