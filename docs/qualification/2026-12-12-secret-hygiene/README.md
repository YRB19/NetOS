# Secret and export hygiene — 12 December 2026

Checkout HEAD `cf074f936ef21881682c98835290f0191097c6c2`, with preceding uncommitted
ADR-67 dependency/storage work preserved. This qualification adds ADR-68 only. Tool logs,
redacted detailed reports, official downloads and fresh isolated installation are retained
under `build/secret-hygiene-qualification-20261212/` locally, outside exports.

Pinned Gitleaks 8.30.1 scans current nonignored source and all reachable Git patches.
Initial default scans each find 59 noncredentials; retain their source bytes and narrow
reviewed exceptions. The first custom provider rule falsely consumes newline-separated
empty assignments; restrict horizontal whitespace and add the regression. Initial failed
verdicts are not accepted as clean. Scoped Ruff formatting initially reports changes;
format only the three new Python files and repeat checks. A standalone merge diagnostic
first uses an interpreter without pytest, then an unresolved Mac temporary path refused by
the symlink guard; neither yields qualification. Put the merge regression in the actual
focused test and run with the locked interpreters. YAML parsing also catches the new
security install command containing `:all:` as a plain scalar; use a block scalar and
repeat parsing both workflows successfully.

Current evidence: 18 focused cases pass on Python 3.12.13 and 3.14.6, plus three default
key-rule canaries appended to retained exception fixtures. The historical canary also
covers a merge-only insertion and subsequent removal; scan merge diffs against each parent. Official fetch command succeeds
and the acquired executable passes checksum/version verification. Previous cumulative ZIP,
previous wheel/sdist and fresh wheel/sdist pass source/history/export scans. Fresh wheel
installation uses locally retained hash-checked runtime wheels; pip check and all seven
installed-artifact cases pass. Frontend 47, import isolation zero violations, mypy 46 source
files and scoped lint/format pass. Configured Python 3.14 full suite: **2,609 passed, seven artifact-lane skips,
115 subtests, 517.39 seconds**. Final merge-parent scanner refinements receive separate
18-case reruns on both supported boundary interpreters and the final source/history/export
gate. Both CI workflow YAML files parse after the quoting correction.

The first assembled source bundle flags three SHA-256 values adjacent to paths containing
“secret” in its digest map. Confirm those shapes, change manifest schema v2 to separate
path/hash records and retain the candidate/report. No scanner exception or rule is changed.

Cumulative source delta, its SHA-256 and the final redacted scan are retained locally in
`build/secret-hygiene-qualification-20261212/delivery.json` and `final-gate.json`. They are
created after these tracked records, avoiding a self-referential report/archive hash.

`preservation.json` checks the starting 270 application payloads, 68 local artifacts,
five raw recordings and 603 source/report/config files. Nine existing documentation/CI
files are intentionally updated; all other checkpoint files remain identical. Prior
qualification records and the preceding verified source archive remain intact.

No hosted CI run, full 3.12/3.13 repeat, global Ruff debt cleanup, vulnerability scan,
credential rotation/revocation, provider access, operator provisioning or actual paper
session is performed. The preceding ADR-67 min/max full suites remain prior scoped evidence.
Pattern/binary/archive limitations are in [the gate contract](../../secret-hygiene.md).

Smallest useful operating experiment remains a permitted prospective finalized-bar/book
capture and an operator-approved intended-host rehearsal. Stop on unresolved source
permission/time/finalization, unknown authority, failed accounting or unconfirmed flatness.
Mechanical qualification does not fill those evidence gaps.
