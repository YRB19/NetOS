# Configured root lint/format — 12 December 2026

HEAD `cf074f936ef21881682c98835290f0191097c6c2`, preserving dirty ADR-67–70 work,
both staged checker deletions, original qualification records and prior delivery.
Initial configured Ruff: **1,703 findings** (1,576 E501), **87 files** needing formatting.
Retain 100 columns/Python 3.12 and E/F/I/UP/B rules; no new suppressions or exclusions.
See [the contract](../../lint-baseline.md) for exact implementation and scope limits.

Mechanical import/format fixes and source wrapping retain original literal values.
Preserve 34 original unused import bindings plus the timezone binding made unused by UTC
modernization. Remove 553 formatting-only markers; remove two obsolete E731 comments
inside helpers converted to defs. No new noqa/type/ruff suppressions are introduced.
All **172** changed Python files match normalized checkpoint ASTs, including literal
values. Four docstring trailing-indent differences are caught and restored explicitly.
An accidental test enum alias collision and wrong unused binding are caught by static
checks before qualification. Actual checker canaries fail for undefined names, long lines
and unformatted code and pass clean input on both locked Python boundary profiles.

Reviewed non-format warnings: explicit strict=False retains existing zip truncation;
the immediate no-order closure binds loop time; the ICICI handler loses a dead URI guard
while active Upstox redaction remains; tests use clear aliases, named helpers, preserved
unused-value evaluation, an immutable hoisted default and exact exception types. The first
focused run uses KeyError for two registry tests and fails: the actual wrapper raises
ValueError. Correct and rerun. These are not claims of reproduced financial defects.

Root Ruff lint/format pass (541 formatter inputs after adding this record/contract);
both boundary interpreters pass mypy on **91 sources**. Focused Python 3.12: **215 passed/34 subtests**. Frontend **47**, canonical
import isolation and unchanged dependency-lock checks pass. Fresh sdist/wheel installations
on 3.12/3.14 each pass pip check and **seven installed-artifact cases**.

Final frozen-source Python 3.14 suite: **2,629 passed, seven artifact-lane skips,
115 subtests, 571.38 seconds**. Final cumulative delivery hashes and the
source/history/export verdict are retained after assembly in the ignored build evidence.

The independent probe suite initially has four collection errors without its import path.
With PYTHONPATH=indian_market_api_probe, separately pass **30 tests/one skip** on each
boundary interpreter. The skip requires absent operator reports. Dotenv is unavailable in
these locked environments and explicitly disabled; no provider/account calls or secret
loading. No probe environment or original reports are synchronized or regenerated.
Application distributions still exclude the probe; the source delta may carry only its
reviewed Python sources, never credential/configuration/report/environment payloads.

Structural evidence normalizes documented imports/aliases, timeout aliases/tuples,
truncating zips, captured time, helper/default forms, dead ICICI guard and narrower test
assertions. It does not prove all runtime inputs, import-order side effects, reflection or
function-name introspection. The operator-preflight Python example has an identical AST.
New source hashes require new approved component bindings, never rewritten old receipts.
Original 68 artifacts, five raw captures and all prior qualification records remain intact.

No full new 3.12/3.13 run or hosted CI is claimed. Existing blocking CI has a locally clean
baseline, not an observed hosted result. Detailed logs, prior failures, frozen sources,
redacted scans and final delivery/hash proof live in `build/lint-qualification-20261212/`.
The project venv, dependency versions, policy versions, rates and risk settings are unchanged.
Actual permitted feed/operator/economic qualification and credential rotation remain open.

Smallest operating experiment: permitted prospective finalized-bar/book capture, then an
approved intended-host rehearsal. Stop on unknown rights, clocks/finalization, authority,
accounting/reconciliation or unconfirmed flatness. No actual paper session or capital use.


Post-export hygiene correction: The first final gate blocks a newly arrived untracked
`key.txt` (absent at checkpoint) and the wrapped known-fake console fixture. Delete the
blocked generated ZIP without printing key values. Keep the operator file in place, set
0600 permissions and add only `/key.txt` to `.gitignore`; this is credential protection,
not a Ruff/source-code exemption. Extend the existing scanner exception only for the exact
new line shape of the already reviewed fake fixture, retaining its exact path/rule/value
constraints and historical shape. Actual Gitleaks accepts that fake line and rejects both
a one-character variant at the same path and the same line at another path. All **18**
scanner regressions pass on each boundary interpreter after this config change. No Python
source changes follow the full suite; no full rerun after the config-only correction is
claimed. The wheel/sdist contain neither scanner config nor ignore policy and are unchanged.
Keep the blocked redacted report/metadata; deliver only the regenerated, rescanned ZIP.
Credential rotation remains unverified. The original operator key is never displayed,
authenticated, copied into the replacement bundle or rotated by the agent.
