# Source and export secret gate (ADR-68)

The offline gate scans nonignored tracked and untracked working source, every reachable
Git patch (`--all --full-history -m`, including deleted files and merge resolutions), and supplied ZIP/wheel/sdist file
members. It complements the existing package content allowlist. It does not authorize
provider use, verify credential rotation, provision an operator or activate paper trading.

Use CPython 3.12–3.14 from the repository setup. Explicitly download the official pinned
scanner once, then scan without network access:

```sh
python -m scripts.fetch_gitleaks build/security/gitleaks
python -m scripts.secret_scan --binary build/security/gitleaks --report build/security/report.json
NETOS_GITLEAKS="$PWD/build/security/gitleaks" python -m pytest -q tests/remediation/test_secret_scan.py
```

Supply each release artifact with `--export /path/to/artifact`. The separate security job
runs source/history and poison tests; installed-distribution jobs also scan their newly
built wheel and sdist. Checkout requires full history. The hosted jobs have not been run
locally. Exit codes: 0 clean in this scope, 1 findings, 2 tool/input/report error. Existing
reports are never overwritten. A skipped local integration test is not scanner evidence;
the security job supplies the verified binary and requires those cases.

`tools/gitleaks-release.json` pins Gitleaks 8.30.1 official archive and executable SHA-256
for Mac arm64 and Linux x64. Both downloaded archives were checked against the official
[release checksums](https://github.com/gitleaks/gitleaks/releases/tag/v8.30.1).
Executable hashes were calculated from their regular `gitleaks` members. Acquisition is
explicit network access; checksums and version are checked again before execution. No
project runtime dependency or global scanner installation is added. Unsupported platforms,
shallow history, changed source/refs/configuration, missing or inconsistent reports,
scanner failures, unsafe archive members and checksum drift refuse a clean verdict.
Release checksum provenance, the OS/interpreter and upstream trust remain dependencies;
this is not a signature verification or vulnerability scan.

The checked configuration extends the default rules and adds provider assignments and
authenticated feed URLs. Inline `gitleaks:allow`, repository ignore files and environment
configuration cannot override the command's explicit reviewed configuration/empty ignore.
Four narrow generic-key exceptions require both the specific source path and the complete
known noncredential line shape: qualification SHA-256 fields, deterministic console order
IDs and two literal fake-key redaction fixtures. No whole-directory exclusions or finding
baseline. Tests inject new secrets into exception paths and inspect deleted history and
exports. Unknown findings block; review their metadata locally without copying values.

Ignored credentials and raw captures are never opened by the source snapshot. A tracked
credential filename fails before its content is read. History scanning necessarily inspects
historical content. Export paths reject credentials, captures, caches, traversal, links,
special members, duplicate files and nested archives, with bounded member/total size.
Reports expose only rule, relative path, line and commit plus source/config/artifact hashes;
the scanner's redacted intermediate report is temporary, and captured tool output is not
printed. Do not publish raw scanner output or put credentials into filenames/commit messages.

This is a pattern scan of source and reachable Git patches, not proof that no secret exists.
Binary/OCR, encrypted/nested archives, ignored files, external copies, unreachable Git
objects and every possible opaque token format are outside the clean verdict. Historical
exposure of the separately ignored probe credentials still requires owner-controlled
rotation/revocation; neither a clean scan nor an expired feed URL establishes that it happened.
Preserve retained evidence; do not rewrite Git history or delete captures as an automatic fix.
