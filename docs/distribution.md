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
This is distribution-content verification, not the still-open repository secret scan.

The installed command is `python -m console_api --root <existing-artifact-directory>`.
A missing root remains an error; no fixture data is manufactured. Checkout tools, including
the synthetic fixture builders and canonical ORB comparison CLI, remain checkout commands.
They are not installed entry points; some intentionally depend on development fixtures.

## Reproduce the acceptance lane

From the repository root, using an available Python interpreter:

```sh
dist_check_root=$(mktemp -d)
python3 -m venv "$dist_check_root/builder"
"$dist_check_root/builder/bin/python" -m pip install build pytest
"$dist_check_root/builder/bin/python" -m build --sdist --outdir "$dist_check_root/sdist"
"$dist_check_root/builder/bin/python" -m pip wheel --no-deps \
  --wheel-dir "$dist_check_root/wheels" "$dist_check_root"/sdist/*.tar.gz
python3 -m venv "$dist_check_root/installed"
"$dist_check_root/installed/bin/python" -m pip install "$dist_check_root"/wheels/*.whl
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

The five artifact tests skip in the ordinary suite unless their three explicit inputs are
set. Partial configuration fails. The separate `Installed distribution` CI workflow runs
the lane on Python 3.12 and 3.14 independently of the existing verification job, whose
repository-wide lint debt remains open. Local results and exact tool versions are in
[the qualification record](qualification/2026-12-10-distribution/README.md). Hosted CI has
not been observed by this local change.

Python support policy (`requires-python >=3.11`), build/runtime dependency bounds and locking,
repository-wide lint/format, broader type checking, checker consolidation and CI secret
scanning remain open. Import/console checks on 3.12 and 3.14 do not establish complete test
coverage on every declared Python version. Packaging does not qualify market data, governed
paper operation, strategy economics or paid service. Stop release qualification if an
expected module/asset is absent, bytes differ, local material appears or the isolated
entry point/import/HTTP checks fail.
