# Root lint and format baseline (ADR-71)

Use the reviewed development lock and run:

```bash
python -m ruff check .
python -m ruff format --check .
python -m mypy --config-file mypy-paper.ini
```

Retain the existing 100-column/Python 3.12 formatter policy and E/F/I/UP/B rule selection.
No new exclusions, ignores, noqa directives or disabled errors establish the clean baseline.
The existing blocking CI lint/format steps now have a locally clean tree to evaluate;
hosted execution is a separate qualification. Ruff discovers Markdown code blocks as well
as Python/configuration files. The operator-preflight example receives formatting only.

The 12 December baseline has 1,703 lint findings (1,576 E501) and 87 files needing formatting.
Apply automatic import modernization/sorting and formatting, remove formatting-only skip
markers and wrap comments. Split constant and formatted string source while retaining its
AST value; continued physical docstring lines and explicit trailing-space escapes preserve
original __doc__ values. Do not reflow serialized messages, cost schedules or payload fields.

Preserve all 34 originally unused imported bindings with explicit same-name aliases rather
than deleting possibly public names/import side effects. Preserve the timezone binding
made unused by UTC modernization too. Python boundary checks verify timezone.utc/UTC and
socket.timeout/TimeoutError identity. Callable moves to collections.abc for annotations;
import ordering changes remain separately subject to runtime and installed-artifact tests.

Other reviewed changes are explicit strict=False for existing truncating zip behavior,
unused local names that retain evaluation, clearer test aliases, named test helpers instead
of assigned lambdas, and an immutable test default hoisted to module scope. Three test
assertions require FrozenInstanceError or the registry's actual ValueError. The research
runner's immediate no-order helper binds its current loop time just as it already binds
candidate/snapshot/decision; no deferred-use defect is reproduced. The ICICI exception
handler loses a dead URI guard copied from the Upstox path: that function never binds uri.
Actual Upstox URI redaction remains intact. These warnings are not claims of newly
reproduced trading defects or stronger zip/input validation.

Compare all 172 changed Python files with checkpoint bytes. Normalize only documented
imports/aliases, equivalent timeout tuples, explicit truncating zips, the captured loop
time/default/helper forms, dead ICICI guard and narrower test assertions. All normalized
ASTs match, including literal values. This bounded structural evidence is not a proof for
all inputs, import-order effects, reflection or function-name introspection. Runtime tests
and clean package installs remain separate requirements. No financial arithmetic, rates,
limits, authority checks, journal fields or policy-version changes are authorized here.

The existing root Ruff scope includes the independent probe's Python sources. Its offline
tests run separately with PYTHONPATH=indian_market_api_probe and dotenv loading disabled;
no provider calls or credential/account material qualify this lint item. The distributable
application still excludes that independent probe. New component source hashes require
new approved bindings; preserve retained receipts/artifacts and their qualifications.
Actual permitted source capture, operator setup, credential rotation and economic evidence
remain open. See the dated qualification and remediation progress for exact local results.

A post-checkpoint private `/key.txt` is ignored and protected locally; root source-code
coverage/rules are unchanged. The existing secret-scanner fake-fixture exception also
recognizes its exact reformatted line shape, with variant/path rejection canaries and
18 scanner tests passing per boundary interpreter. See the dated record; no credential
values are shipped and no rotation or provider authentication is claimed.
