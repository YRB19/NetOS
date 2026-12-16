# Reviewed dependency installation (ADR-67)

NetOS supports Python **3.12 through 3.14** (`>=3.12,<3.15`). The local default in
`.python-version` is 3.14. CPython is the qualified implementation; other implementations
and Python 3.11/3.15 are outside the qualification contract. CI tests all three minors;
local evidence identifies which exact interpreter patches actually ran.

`runtime.txt` contains the six runtime distributions; `dev.txt` contains runtime plus
pytest/Ruff/mypy and their closure; `build.txt` contains build/setuptools/wheel and their
closure. Every registry distribution has an exact version and SHA-256 hashes. Platform
markers retain conditional dependencies; locks are universal resolution artifacts, not
claims of testing every architecture or operating system. The chosen runtime/development
versions match the existing project environment; the backend/tools match the preceding
build evidence. No financial, source, strategy or authority policy changes.

## Install in a fresh environment

```sh
python3.14 -m venv /tmp/netos-reviewed-dev
python3.14 scripts/lock_dependencies.py
/tmp/netos-reviewed-dev/bin/python -m pip --isolated install \
  --require-hashes --only-binary=:all: \
  -r requirements/dev.txt -r requirements/build.txt
/tmp/netos-reviewed-dev/bin/python -m pip --isolated install \
  --no-deps --no-build-isolation -e .
/tmp/netos-reviewed-dev/bin/python -m pip check
/tmp/netos-reviewed-dev/bin/python -m pytest -q
```

For an application-only installation, use `runtime.txt`, then install the locally built,
reviewed NetOS wheel with `--no-deps`. Do not install the project first: that would allow
an independent resolution outside the hash locks. Build the sdist and wheel with the
locked build environment and `--no-isolation` / `--no-build-isolation`; never allow an
unlocked ephemeral backend resolver. See [distribution instructions](../docs/distribution.md).
The local first-party artifact is verified by exact content and retained artifact hashes;
third-party hash mode is deliberately a separate installation step.

The Python executable, its patch version, pip seeded by `venv`, OS libraries, package index
availability, GitHub actions and the lock compiler binary are bootstrap inputs. They are
not made reproducible or independently trusted by these package hashes. In particular,
this does not establish bit-identical wheel builds, package vulnerability review, source
rights, operational qualification or a paper-trading authorization. The project environment
is never automatically synchronized or upgraded by these commands.

## Review and regenerate

The stdlib-only check `python scripts/lock_dependencies.py` runs offline, verifies the
input/lock digest record, enforces hashed exact registry pins and checks direct versions,
build backend and shared runtime/development/build versions. It does not resolve a graph;
fresh hash-enforced installations, `pip check` and artifact tests verify that separate
property. A changed input, missing file, unhashed requirement, differing version or stale
record fails before CI installation. No credential-bearing index configuration is emitted.

Use the already installed **uv 0.11.25** for regeneration:

```sh
python scripts/lock_dependencies.py --write
# For a deliberately reviewed update, edit pyproject.toml/build.in first, then:
python scripts/lock_dependencies.py --write --upgrade
```

The first command preserves existing pins as constraints. The second permits transitive
updates; inspect the entire diff and repeat fresh min/max installations, tests and packaging.
Both resolve through the configured registry and require network/cache metadata; neither
installs packages or modifies authority. Regeneration is an explicit developer operation,
not a normal CI action. No automatic update schedule is introduced.

The lock workflow follows [uv's compile contract](https://docs.astral.sh/uv/pip/compile/).
Installation uses [pip hash mode](https://pip.pypa.io/en/stable/topics/secure-installs/)
and binary-only artifacts. Hashes ensure installed bytes match the reviewed lock; they do
not by themselves establish that a package is benign. Documentation checked 11 December 2026.
