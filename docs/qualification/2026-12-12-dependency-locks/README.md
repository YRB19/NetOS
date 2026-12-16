# Reproducible dependency installation — 12 December 2026 (ADR-67)

Implementation began 11 December; final qualification resumed 12 December after temporary
environments/logs were lost. Interrupted full suites have no passing claim. Rerun final
evidence in ignored `build/dependency-qualification-20261212`.

Start from clean HEAD `cf074f9`; no agent commit/push. Scope: supported Python metadata,
three exact hashed third-party profiles, offline input/lock drift checks, explicit uv
regeneration, locked builds/installs, independent CI test matrices and installed dependency
closure regressions. Frontend and financial/authority policy bytes are preserved. One
shared atomic-JSON helper changes after the minimum-version memory test reproduces a defect.
The historical feed/operator evidence is untouched.

Fourteen drift/refusal cases pass in clean locked Python 3.12 and 3.14 development environments.
All seven installed-artifact cases pass against each clean locked runtime environment;
`pip check` passes for all four environments. Deliberately corrupted third-party hashes
are refused. Actual wheel installation is refused on 3.11 and 3.15 at a no-install dry run.
Regeneration with uv 0.11.25 reproduces all three locks and the record byte for byte.
Binary-wheel downloads for Linux x86_64 CPython 3.12/3.13/3.14 succeed with required hashes;
this proves artifact availability, not Linux execution or a hosted CI result.

The initial scoped lint finds an unused test import; remove it and format the packaging
assertion. Initial YAML parsing rejects plain command scalars containing `:all:`;
use block command scalars and successfully parse both workflows. After the interruption,
the relocated local 3.14 launcher fails to find its standard library when bootstrapping a
venv; preserve the failure and use intact Homebrew CPython 3.14.6 instead. The first offline
3.12 runtime installation cannot find a compatible charset-
normalizer wheel because the wheelhouse was populated by 3.14 only. Add the actual hashed
3.12 ABI wheel and repeat successfully; no dependency pin or source policy is weakened.

The first recreated full 3.14 suite passes 2,591 tests plus 115 subtests with seven skips.
The corresponding 3.12 suite has one failure (2,590 passed): the existing bounded-memory
large-journal test observes 26,488,602 transient bytes, exceeding the unchanged 8 MiB bound.
Stream encoder chunks into the same temporary-file/fsync/replace path; do not relax the
regression. Final validation repeats the rebuilt artifact lane and both full suites after the repair:

- CPython 3.12.13: **2,591 passed, 7 artifact-lane skips and 115 subtests / 561.48 seconds**.
- CPython 3.14.6: **2,591 passed, 7 artifact-lane skips and 115 subtests / 528.88 seconds**.

All 38 storage/restart/dependency regressions and seven rebuilt-artifact cases pass on each
interpreter. Exact commands, versions, artifact/log hashes and preservation are retained in
`verification.json` and `preservation.json`. The memory threshold remains 8 MiB; encoding
bytes and atomic replacement/cleanup are preserved.

Scoped lint/format, import isolation, domain/shared typing and 47 frontend tests pass.
Global static debt and wider typing remain open. Python 3.13 has no local execution claim;
CI matrices are configured but hosted runs are unobserved. Interpreter/pip/OS/compiler and
registry bootstrap trust, bit-identical build reproducibility, vulnerability scanning and
other platform qualification are outside the package-lock contract.

The previous temporary archive did not survive. Its 137 cumulative source/report paths
are reconstructed from the baseline-to-HEAD Git delta, preserving all tracked historical
evidence and the three documented legacy deletions; do not claim the unavailable prior
ZIP CRC was rechecked. The new cumulative archive includes the current files; CRC, exact membership/current bytes,
manifest and adjacent SHA-256 are verified after final documentation is written. It is
`build/netos-remediation-4d3caf7-dependency-locks-20261212.zip`.
No credentials, raw recordings, local artifacts, environments,
caches, built distributions or reviews are exported in the source delta.

**Paper status remains blocked.** Source book-clock and finalized-publication/revision
semantics, permission and approved actual operator provisioning remain missing. Next is a
permitted prospective regular-session capture with pinned instrument/session evidence,
then actual approved bound preflight/rehearsal. Stop on unknown source/time/authority,
accounting mismatch, insufficient headroom, unconfirmed/late cancellation or missed flatness.
Preserve positions and evidence. No real/actual paper session, promotion, economic evidence,
financial/authority default change, authenticated provider call or private-key read occurs.

Sources checked 11 December 2026: [uv compile](https://docs.astral.sh/uv/pip/compile/),
[pip hash mode](https://pip.pypa.io/en/stable/topics/secure-installs/).
