# Session-extension verification — 5 December 2026

Evidence: actual-provider capture remapping plus synthetic boundary regressions.
No market/account API, paper order, actual operator grant or profitability result.

Starting checkout b310e8e907169320b2d552d60a0e51d01bdb8586 already contains the prior
uncommitted original-frontend and auction-fence work. A private starting manifest hashes
18 dirty/untracked files; extensions are intentional and unrelated dirty sources, the
previous qualification report, original frontend entry/style and 66 artifact files are
preserved. No agent commit/push, dependency change, deployment or credential operation.

The initial 31-test module reproduces 28 failures and three passing controls before
implementation. Three further regressions reproduce duplicate-field erasure. Additional
controls cover partial auction messages, missing proto3 eligibility and invalid times.
The strict duplicate check exposed an inadvertently duplicated LTPC in one fixture;
the fixture is corrected to contain one valid LTPC with the wrapped indicative price.
Interrupted full runs are not reported as passes. Final test counts and source hashes
are recorded in verification.json after the final run completes.

Final configured backend suite: **2,327 passed + 115 subtests / 371.93 seconds**.
Focused feed/mapper/readiness/recovery/startup suites: **198 passed + 4 subtests / 16.05 seconds**.
All **47** existing frontend checks pass. No operating or profitability gate is closed.

The private 4 December raw capture has SHA-256
`0cc103a17cbd0c66c8ee2afeb5981fbcc9fece47681949a79a48d6511d0504f8`.
Offline remapping retains 11 frames, 10 quotes, zero rejections and ten UNKNOWN quote
sessions. Unknown-field count drops from 74 to zero; four closing-auction events now
retain CAS_LM_START and their distinct provider transition times. No raw data is shipped.

Import isolation passes with zero violations; the existing mypy domain/shared scope
passes 46 files. The unchanged frontend suites pass 47 cases. Three new/modified
test/pipeline files pass scoped Ruff lint/format. Existing mapper/contract E501 debt is
retained, with no lint findings on added source lines. Global Ruff/format, clean-wheel,
Python 3.12, regular-market/transition and operating qualification are not rerun or gained.

Contract, sources, limitations and stop criteria: [session-extension decoding](../../upstox-session-extensions.md).
The [audit plan](../../audit-reconciliation-and-plan.md) is explicitly incomplete.
Intraday execution/square-off, provider eligibility/clock/source/rights qualification,
approved operator setup and AI/MCP orchestration remain open.
