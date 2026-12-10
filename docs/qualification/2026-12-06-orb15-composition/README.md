# ORB-15 composition verification — 6 December 2026

**Synthetic offline engineering evidence only.** No provider/account API, actual
operator grant, promoted strategy, paper order, AI/MCP connection or profitability result.

Clean starting and verification HEAD: `1b00b9caeb2f26a8c684094d8e2070d5099f9192`. The owner externally committed
the previous batch before this turn. Snapshot 547 tracked files and preserve unrelated
sources, risk defaults, fees/authority, all frontend files, 66 original artifacts and
previous qualification records. No agent git commit/push or dependency change.

Eighteen initial contract tests fail because the composition module does not yet exist;
these are missing-feature tests, not 18 separate defects. The first implementation exposes
an unused entry remainder adding shares at a cheaper later quote. Freeze the repriced
total entry share ceiling so it can only shrink. A synthetic 50% candidate is correctly
rejected by the original 40% fixture risk policy; happy fixtures explicitly use a compatible
synthetic policy and a separate regression retains that veto. Fix the UNKNOWN-availability
fixture to have no asserted availability, preserving canonical validation.

The expanded tests cover fixed decision clocks without a quote at signal time, frozen
range-low stops, target recalculation from actual weighted partial fills, cumulative fees
and scenario/reserve/exposure budgets, entry-ceiling refusal, unrelated/different-ledger
candidate substitution, missing/late/adjusted/wrong-source bars, revisions before/after
selection deadlines, malformed/mismatched policies, pipeline risk and actual stop gaps.
An exercised gap loss exceeds the scenario allowance and is retained truthfully. Earlier
intraday run/config payloads and pipeline config identity match their old form, including
the dataclass type marker. Source-prefix changes participate in identity.

Final focused suites: **276 passed / 11.18 seconds**. ORB module: **51 cases**.
Final full configured suite: **2,443 passed + 115 subtests / 439.27 seconds**.
Frontend: **47 passed**. Import isolation: **zero violations**. Mypy domain/shared:
**46 files pass**. Scoped Ruff lint/format pass on ORB module, intraday replay and new tests;
existing legacy lint remains, with zero findings on added source lines. Global lint/format,
clean-wheel and Python 3.12 checks are not rerun or gained. No interrupted full attempt.

This closes the bounded offline ORB-15 research composition step only. Source/calendar/
book/finalization/rights qualification, comparative baseline/holdout evidence, a governed
actual paper composition, operator provisioning/retention/recovery and AI/MCP remain open.
The audit remains incomplete. Declared source labels and scenario caps grant no permission
or guaranteed loss ceiling. Source hashes and preservation are in [verification.json](verification.json).
Contract, next experiment and stop criteria: [ORB-15 composition](../../orb15-composition.md).
