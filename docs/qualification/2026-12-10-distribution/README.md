# Installed distribution qualification — 10 December 2026

Checkout HEAD: `1b00b9caeb2f26a8c684094d8e2070d5099f9192`, with preceding ORB
composition/evaluation changes already dirty. Preserve the starting 559 tracked/untracked
source/report files except the eight intentional packaging/status/documentation edits.
All starting frontend sources and 68 local artifact files remain hash-identical. The new
frontend package marker adds no UI behavior. No agent commit/push, provider/account or
credential action is performed.

Before the fix, all five artifact regressions fail. This is one packaging defect with
multiple affected boundaries, not five independent production defects. The old wheel
contains 176 Python files and omits 80 existing application files plus all eight frontend
assets. Source copies include only synthetic exclusion sentinels in private/test paths;
no actual private data is copied. After the fix, the wheel contains 257 Python files
(including one new frontend package marker), eight frontend assets and four metadata files.

Build a source distribution from the actual checkout, then build a wheel with only that
sdist as input. Install it into separate fresh Python 3.14.6 and 3.12.13 virtual environments.
The final five tests pass on both: complete application/asset membership and bytes, bounded
sdist membership, 256 isolated imports with installed-file origin checks, the module entry
point and actual HTTP responses. The HTTP probe checks every asset, API health, non-loopback
refusal, POST refusal, traversal rejection, Host validation and no artifact-root writes.
Both installed environments pass `pip check`.

Full configured regression suite: **2,472 passed, 5 artifact-lane skips and 115 subtests
passed in 416.74 seconds**. Separate final artifact lanes: **five passed on 3.14.6 in 0.98
seconds** and **five passed on 3.12.13 in 0.96 seconds**. Frontend: **47 passed**; import
isolation: **zero violations**; mypy domain/shared: **46 files passed**. Scoped Ruff
lint/format and `git diff --check` pass.

Artifact probes always run `-I` outside the checkout. They cannot inherit repository paths
from pytest/conftest or editable installs. Artifact tests explicitly skip in the ordinary
suite without their three input variables; a partially supplied configuration fails.
A separate CI workflow exercises the complete build/install/test lane on Python 3.12 and
3.14. Hosted execution has not been observed. This local import/console evidence does not
establish full application test coverage on Python 3.12 or all declared Python versions.

The project development environment and runtime dependency bounds are unchanged. Transient
build/install environments install build tools and the already-declared runtime requirements;
exact versions, commands, final regression results and artifact hashes are in
[verification.json](verification.json). Preservation hashes are in
[preservation.json](preservation.json). Scoped lint/format, frontend, import-isolation and
the existing type-check scope pass. Repository-wide lint/format and broader typing are not
closed by this work.

F11's package/assets and clean-install acceptance are closed locally. Dependency locking,
Python support policy, global lint/format, checker consolidation, secret scanning and wider
CI remain mechanical work. Qualified history/book evidence, actual governed paper operations,
operator provisioning/recovery, economic evidence, AI/MCP connection and paid-service gates
remain open. No economic or operational promotion is inferred.

The cumulative delta retains the previous archive's source/report paths at current bytes,
plus this batch's files and the three existing standalone-page deletions. Manifest/CRC,
membership, payload/current hashes and SHA-256 are checked. Wheels, source distributions,
credentials, raw market records, local artifacts, virtual environments, caches and reviews
are excluded. The next unblocked mechanical step is dependency/Python support policy and
locking; the research path still needs qualified permitted inputs. Stop on missing/changed
expected files, unexpected distribution material or failed isolated execution.
