# Feed clock evidence qualification — 14 December 2026

Checkout HEAD `cf074f936ef21881682c98835290f0191097c6c2`, with existing uncommitted
remediation work preserved. This qualifies a new host evidence tool, not a feed or
trading session. [Summary](summary.json) distinguishes those claims.

The collector retains ordered, bounded, fixed-route GET responses and separate
local/source clocks. Inspection reconstructs only locally ingested prefixes and
retains successive candle versions without future knowledge. It cannot manufacture
source book times, finalized bars, account authority or provider guarantees.

Both supported interpreters pass **196 tests and 4 subtests**, including 41 new
collector cases. Focused command:

```bash
python -m pytest -q tests/remediation/test_upstox_clock_evidence.py tests/remediation/test_execution_quotes.py tests/remediation/test_governed_orb15.py tests/remediation/test_governed_intraday.py tests/remediation/test_paper_rehearsal_readiness.py tests/slice13b/test_upstox_mapper.py
```

Use the qualified interpreters under `build/dependency-qualification-20261212/dev-314`
and `dev-312`, not the host Python. Root Ruff lint/format, canonical architecture,
paper-core mypy and source/history secret checks pass. Existing execution gates
continue to refuse unqualified books and minutes. No production feed/execution
module or dependency changes in this remediation. No full-suite, frontend, installed
package or hosted-CI rerun is claimed.

Ignored local evidence is retained under `build/feed-clock-evidence-20261214/`:

- `tests314.log`, `tests312.log`, `lint.log`, `format.log`, `arch.log`, `typing.log`.
- `synthetic-receipt.json` and two `TEST-ONLY-future-*` captures/inspections: future
  closes differ while the earlier observed knowledge is identical. All evidence is
  manufactured, with zero qualified source books/minutes and no execution.
- `actual-capture-refusal.json`: absent analytics-token environment causes exit 2,
  no output capture and no network attempt. No credential file is read.
- `readiness.json`: five original captures remain unqualified; actual operator
  preflight/session are absent. The diagnostic itself grants no authority.
- `cas-amendment-selected-check.json`: owner-selected 15:05 liquidation, flat before
  15:10, expiry 15:15 IST; existing constructor/policy validation passes. The original
  frozen packet remains unchanged; amended hashes must be rebound before signing.
- `secret-report.json`, `checkpoint.json` and `preservation.json`: source/history
  gate and original artifact/index/root/frozen-checkout preservation receipts.

The [capture guide](../../provider-qualification/upstox-prospective-evidence.md) is
the smallest next diagnostic. Stop on missing credentials, source ambiguity, HTTP
errors, clock inconsistency, truncation or capacity bounds. Before trading, resolve
the [source contract](../../provider-qualification/upstox-clock-contract.md), actual
operator deployment, signed bindings and intended-host recovery/STOP rehearsal.
