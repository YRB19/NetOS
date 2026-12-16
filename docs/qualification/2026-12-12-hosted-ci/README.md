# Hosted CI handoff — 12 December 2026

Baseline HEAD `cf074f936ef21881682c98835290f0191097c6c2`; preserve dirty ADR-67–71
work, both staged legacy-checker deletions, original artifacts/captures and earlier
qualification records. This increment changes frontend test selection/CI and documentation.
Application Python sources, settings, policy versions and dependencies remain unchanged.

Reproduced omission: npm selects three frontend files and passes 43 tests; all four files
contain 47, including four market-observation cases. Use `npm test --prefix frontend`,
selecting `tests/*.test.mjs`. Add an independent Node 24 CI job with read-only contents,
nonpersistent checkout credentials, verified/pinned setup-node v7, no package-manager
cache and no dependency install or build. Local and hosted results are distinct.

## Observed hosted baseline

Read-only GitHub requests outside the sandbox succeed using the existing login. The
sandbox's initial invalid-auth result does not establish revoked credentials. Repository
[`YRB19/NetOS`](https://github.com/YRB19/NetOS) is public. Existing main HEAD is the
baseline above. Its [CI run](https://github.com/YRB19/NetOS/actions/runs/48627000184)
fails lint; downstream checks are skipped. The old
[installed-distribution run](https://github.com/YRB19/NetOS/actions/runs/48627000295)
passes Python 3.12/3.14. Neither result qualifies the unpublished ADR-67–72 tree.
Only job/step metadata is inspected; no secret-bearing job logs are copied.

## Local handoff

Branch: `codex/hosted-ci-qualification-20261212`.
An isolated local worktree prepares the cumulative reviewed source delta. No public
push, PR, merge or deployment occurs. Owner authorization is required before publicly
publishing the pending code. Keep private credential files, raw captures, original
artifacts, probe configuration/reports/environments and historical reviews out of the
payload; retain them unchanged locally. Preserve the original index and checkout.

Local checks on the isolated source tree all pass:

| Check | Observed result |
|---|---|
| npm before correction, installed Node 20.20.2 | 43 passed; four cases omitted |
| corrected npm, installed Node 20.20.2 | 47 passed |
| corrected npm, isolated official Node 24.11.1 | 47 passed; zero skips |
| Ruff lint / format | pass / 542 inputs already formatted |
| configured mypy, locked Python 3.14 | pass, 91 source files |
| canonical architecture / stdlib boundary poisons | zero violations / 10 passed |
| lock contract | pass, offline, no installation |
| actual pinned-scanner regression cases | 18 passed |
| workflow YAML parse | all three workflows parse; independent frontend job uses npm command |
| whitespace | pass |

Download the official Node 24.11.1 macOS arm64 archive into ignored build evidence;
verify its SHA-256 against the official HTTPS SHASUMS256.txt before execution. The global
Node install and project venv stay untouched. This tests one Node 24 patch locally;
it does not establish Ubuntu runner or action execution. Verify the official setup-node
v7 tag resolves to `8fccf151e3ba8038c300f83b40c8fd1e94f9c5ce` and pin that commit.

All **271 checkpoint application sources**, **68 original artifacts**, **five raw
captures**, prior qualification records and both original staged deletions are preserved.
Of 628 checkpoint source/config/report files, 618 stay identical and ten deliberately
change; see [preservation](preservation.json). The prior source ZIP remains immutable.
The isolated worktree matches all current nonignored source except excluded historical
reviews, with five required legacy deletions applied. No private key is copied.

No new full Python suite or wheel/sdist rebuild is run for this configuration/documentation
increment. Application Python bytes match the previously qualified ADR-71 tree, whose
2,629-pass suite is prior evidence, not a new run. Source/history/export scanning and the
exact local commit/archive hashes are retained after final assembly in ignored build
records. A clean scan is required before public handoff; it does not prove rotation of
historically exposed credentials or confer source/provider rights.

Evidence/logs, final scan/commit/hash proof and draft PR body:
`build/hosted-ci-qualification-20261212/`.

## Next experiment and stop criteria

After explicit public-publication authorization, push only the prepared branch and open
a draft PR against main. Observe CI, installed-distribution and secret-hygiene workflows
on its exact source revision. Stop for secret findings, source drift, missing/skipped
required checks or any failure; keep the PR unmerged. Passing workflows closes hosted
mechanical qualification only. No authority to merge, deploy or activate paper trading.

Next operating experiment remains a permitted prospective finalized-bar/book capture,
then an approved intended-host operator rehearsal. Stop on unknown rights, source clocks
or finalization, unapproved authority, accounting/reconciliation uncertainty or unconfirmed
flatness. Feed/operator provisioning and credential rotation remain unverified; no actual
paper session, operating/economic qualification or audit completion is claimed.
