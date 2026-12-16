# Wider blocking paper-core typing — 12 December 2026

HEAD `cf074f936ef21881682c98835290f0191097c6c2`, preserving dirty ADR-67/68/69
work and both staged wrapper removals. Close the scoped wider/blocking typing item;
actual feed/operator, credential-rotation and economic evidence gates remain open.

Initial exploratory check: 54 errors in ten files across 84 selected sources, including
followed governance modules. Explicit governance selection yields 91 files with the same
54 errors. The checked configuration enables unannotated-body and missing-import checks
and retains unused-ignore detection. Correct state/container types, journal TypedDicts,
precise broker-status types, local variable names and ten narrow casts after existing
validation facts. Remove two obsolete ignores. An initial Fill import incorrectly names
a nonexistent module; the configured missing-import check catches it and it is corrected
to the existing order_request module. Scoped import sorting and two formatting changes
are rechecked. The first full suite catches duplicate private journal TypedDict names:
2,628 pass and the existing class-uniqueness check fails. Use distinct account/execution
names without changing fields; that regression and all six type-gate cases then pass.
Retain the failed run, rebuild distributions and repeat qualification. No new ignores,
disabled errors or excluded source files.

Both locked Python 3.12.13/3.14.6 environments pass the 91-file configured check. Six
actual-checker tests copy application code/config: clean source passes, and a string
OrderRequest quantity in an unannotated body is rejected in all five selected families.
Focused ownership/lifecycle/reconciliation/gate suites pass **144 tests and five subtests**
on each interpreter. Fresh wheel installations with hash-checked retained runtime wheels pass pip check and
all seven installed-artifact cases on each boundary interpreter. Scoped lint/format,
frontend 47, import isolation and lock-contract checks pass. A ten-module lint comparison
finds one added overlong cast line; wrap it without changing the AST and rebuild artifacts.
Final changed-module counts retain the preceding 76 E501/one UP035 findings and remove two
import-order findings; repository-wide Ruff debt remains open. The second full run
reports 2,628 passes and one STOP-case binding refusal: the line wrap changes the source
fingerprint after strategy construction, so its cached policy hash differs. Identical AST
does not authorize a changed source binding. The frozen-source isolated case passes;
pin all 271 application hashes and rerun the full suite without application edits.

Final Python 3.14 full suite: **2,629 passed, seven artifact-lane skips, 115 subtests,
525.80 seconds**. The cumulative delta and final source/history/export gate follow
assembly; delivery hashes and verdict are retained in the ignored build evidence.

`runtime-shape.json` locally compares every changed application module with pre-change
HEAD bytes verified against checkpoint hashes. Normalize typing imports/annotations,
private TypedDicts, no-op casts, reviewed local aliases and the equivalent None-module
fingerprint guard. All ten normalized ASTs match. This verifies that reviewed arithmetic,
branching and serialized-field structure are retained under those normalizations; it is
not a proof for all possible runtime inputs or import side effects. Runtime tests and
clean installed-artifact checks remain separate requirements.

Independent blocking CI is configured for all supported Python minors, with locked tools
and actual quantity poisons. The previous advisory step is also blocking. No hosted CI
execution is claimed. Static typing remains gradual: unannotated signatures and validated
JSON boundaries contain Any; casts are not runtime checks. No full-repository strict
coverage, source permission or operator authority follows from a passing type checker.
See [the contract](../../paper-core-typing.md).

Preserve 261 of the 271 starting application payloads byte-for-byte; ten modules carry
reviewed typing/narrowing changes. All 68 artifacts, five raw captures, original
qualification files and prior cumulative archive remain unchanged. New source hashes
require new approved component bindings; never rewrite historical receipts/artifacts.
No project-venv synchronization, dependency version change, real keys, provider login,
operator provisioning, actual paper session or capital use. Local evidence/builds and
final source-delta/hash/secret reports live in `build/typing-qualification-20261212/`.

Smallest operating experiment remains permitted prospective finalized-bar/book capture
and an approved intended-host rehearsal. Stop on unresolved permission, clocks/finalization,
authority, accounting or unconfirmed flatness.
