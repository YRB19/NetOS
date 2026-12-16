# Canonical architecture checker — 12 December 2026

HEAD `cf074f936ef21881682c98835290f0191097c6c2`, with preceding dirty ADR-67/68
work preserved. Close the scoped single-checker mechanical item. Actual source/operator,
credential-rotation and economic gates remain open. No actual paper session is run.

All three preceding commands are reconstructed from HEAD bytes verified against checkpoint
hashes. Clean, forbidden-import and cycle verdicts/output are identical before consolidation
and remain identical afterward. The default root is already correct; the initial index
suspicion is disproved. A nonexistent root wrongly returns exit 0 through all three.
The first ten regression cases produce six failures and four passes, then all pass.

Initial installed probes reveal an additional false-clean case: an ancestor named `build`
hides all rule-scan files. Four added regressions fail, covering `build`, `.venv`,
`node_modules` ancestors and only excluded source. Apply existing exclusion names relative
to the requested root, and require eligible plane source before claiming a clean scope.
Old commands all wrongly pass the three parent-path poisons; final command rejects them.
Rule definitions remain byte-identical. The graph AST except usage docstring is unchanged.
Static-analysis and scope limits remain in [the contract](../../architecture-checker.md).

The two wrappers are removed using `git rm`; only those removals are staged. Existing dirty
work stays unstaged. Active tests/docs use the canonical API/CLI; historical invocation
records and original qualifications stay intact. The new independent CI job needs stdlib
only and executes actual forbidden-import poisons, separately from inherited lint debt.

Final focused runs: **69 tests, 38 subtests** on each of Python 3.12.13 and 3.14.6.
The independent stdlib unittest lane passes 10 cases. Scoped lint/format pass; mypy covers
47 source files; frontend passes 47 cases. Initial formatting reports the new test file;
format and repeat. The first 3.12 offline installation lacks matching wheels; download
using the unchanged hash lock. Initial 3.14 installed tests pass seven artifact checks,
but its explicit forbidden-root probe fails due to the parent-path defect, so that attempt
is not accepted as final qualification. Retain its evidence. Interrupt the first full suite
after finding the defect and restart against the final repair. Final fresh wheel installations now pass **seven installed-artifact checks and six explicit
isolated CLI scenarios on each of 3.12/3.14**, including the formerly false-clean root under
`build`. Both pip checks pass. Source/history and final wheel/sdist scans pass. Final configured Python 3.14 suite: **2,623 passed, seven artifact-lane skips,
115 subtests, 519.04 seconds**. Both artifact lanes separately pass those seven checks.
Interrupted/failed attempts are retained and are not accepted as final qualification.
The cumulative source ZIP, its hash and final source/history/export gate are created after
these tracked records, under local `delivery.json` and `final-gate.json`, avoiding a
self-referential archive/report hash.

Preserve all 68 local artifacts and five raw recordings. Of 270 prior application payloads,
267 are byte-identical; only rule-scanner exclusion scope, CLI and graph usage text change,
plus the one new API module. No risk/sizing/order/fee, UI or authority policy changes.
New source hashes require new bound artifacts before operator activation; preserve old ones.

Detailed local logs, clean installations, redacted secret scans and cumulative-delivery
metadata are retained under `build/checker-qualification-20261212/`. No hosted CI run,
full 3.12/3.13 rerun or global Ruff cleanup. The broad starting Ruff measurement remains
1,705 findings and 87 unformatted files; this separate remediation is still open.

Smallest operating experiment remains a permitted prospective book/finalized-bar capture
and approved intended-host rehearsal. Stop on unresolved permission, source clocks or
finalization, authority, reconciliation or unconfirmed flatness.
