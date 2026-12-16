# Installed distribution contract (ADR-62)

The wheel contains the first-party application families, their regular Python subpackages,
and the eight existing `frontend/public` HTML/CSS/JavaScript assets. Explicit family
allowlisting keeps unrelated root directories out; automatic subpackage discovery prevents
the old hand-maintained package list from omitting live feeds, governance and research code.
`frontend/__init__.py` is a distribution marker. The console keeps its existing sibling
`frontend/public` lookup, URLs, bytes and read-only/loopback restrictions.

`MANIFEST.in` also bounds the source distribution. Probe projects, development tests/tools,
documents, local observations/captures, credentials, caches and build outputs are excluded.
Explicit public package data is enabled without automatically collecting other local files.
The independent [secret gate](secret-hygiene.md) also scans source/history and built artifacts;
content allowlists and credential rotation remain separate obligations.

The installed command is `python -m console_api --root <existing-artifact-directory>`.
A missing root remains an error; no fixture data is manufactured. Checkout tools, including
the synthetic fixture builders and canonical ORB comparison CLI, remain checkout commands.
They are not installed entry points; some intentionally depend on development fixtures.

## Reproduce the acceptance lane

From the repository root, using supported CPython 3.12–3.14 (default 3.14):

```sh
dist_check_root=$(mktemp -d)
python3 -m venv "$dist_check_root/builder"
python3 scripts/lock_dependencies.py
"$dist_check_root/builder/bin/python" -m pip --isolated install \
  --require-hashes --only-binary=:all: -r requirements/build.txt -r requirements/dev.txt
"$dist_check_root/builder/bin/python" -m build --no-isolation --sdist --outdir "$dist_check_root/sdist"
"$dist_check_root/builder/bin/python" -m pip --isolated wheel --no-deps --no-build-isolation \
  --wheel-dir "$dist_check_root/wheels" "$dist_check_root"/sdist/*.tar.gz
python3 -m venv "$dist_check_root/installed"
"$dist_check_root/installed/bin/python" -m pip --isolated install \
  --require-hashes --only-binary=:all: -r requirements/runtime.txt
"$dist_check_root/installed/bin/python" -m pip --isolated install --no-deps "$dist_check_root"/wheels/*.whl
"$dist_check_root/installed/bin/python" -m pip check
NETOS_WHEEL="$dist_check_root/wheels/trading_system-0.1.0-py3-none-any.whl" \
NETOS_SDIST="$dist_check_root/sdist/trading_system-0.1.0.tar.gz" \
NETOS_INSTALLED_PYTHON="$dist_check_root/installed/bin/python" \
  "$dist_check_root/builder/bin/python" -m pytest -q tests/packaging
```

The source distribution is the wheel's only build input. The installed environment does
not inherit development packages. Acceptance compares exact application source/asset bytes,
restricts distribution metadata, imports every application module in isolated Python (`-I`)
outside the checkout, checks installed-file origins, runs the console module entry point,
and exercises real HTTP responses for all eight assets and API health. It also checks
non-loopback refusal, POST refusal, traversal rejection, Host validation and an unchanged
empty artifact directory.

The seven artifact tests skip in the ordinary suite unless their three explicit inputs are
set. Partial configuration fails. The separate `Installed distribution` CI workflow runs
the lane on Python 3.12, 3.13 and 3.14 independently of the existing verification job, whose
repository-wide lint debt remains open. Local results and exact tool versions are in
[the ADR-67 qualification record](qualification/2026-12-12-dependency-locks/README.md).
Earlier packaging evidence remains in its original dated record. Hosted CI has
not been observed by this local change.

ADR-67 bounds Python support and locks runtime/development/build dependencies; see
[dependency installation](../requirements/README.md) and its dated qualification evidence.
The artifact lane also checks Python metadata and the exact installed runtime dependency
closure. Repository-wide lint/format, broader type checking, checker consolidation and CI
secret scanning remain open. Local results do not establish hosted CI or every platform.
Packaging does not qualify market data, governed
paper operation, strategy economics or paid service. Stop release qualification if an
expected module/asset is absent, bytes differ, local material appears or the isolated
entry point/import/HTTP checks fail.
