# Synthetic first-session preflight rehearsal — 4 December 2026

Baseline `749edd578f98a769a086ab1e832395432c4e80c7` plus this remediation delta.
Evidence class: **SYNTHETIC_ENGINEERING**. No actual provider or operator account is used.

Command:

```bash
.venv/bin/python -m pytest -q \
  tests/remediation/test_paper_operator_preflight.py::test_strict_first_start_partial_fill_stop_and_fresh_process_inspection \
  --basetemp /tmp/netos-operator-preflight-20261204
```

The selected output directory was new before this run. Never reuse it: pytest's basetemp
option removes an existing directory. Result: **1 passed / 1.44 seconds**.

[Preflight report](first-start-preflight.json) passes its local checks while explicitly
returning execution/operating qualification false. The synthetic fixture uses a 30-second
session, 20-action cap, three-second action timeout, 50 ms heartbeat, two-second local
fence-to-cancellation budget, four record/check and 1,024-byte history reserves, and 1 MiB
free-space reserve. These are test settings, not proposed operating defaults.

[Session evidence](first-session-evidence.json): six admitted actions, partial fill,
zero duplicate financial effects, unchanged STOP cash/fill/fee state and confirmed cancellation.
Operator-request-to-observed-cancellation **0.111 seconds**; local fence-to-cancellation
**0.060 seconds**. Closed risk/account evidence remains complete. A separately launched Python
process reconstructs the account read-only with reopening false; original bytes stay intact.
The owner/watchdog are joined after close. No unattended/full-day capacity or latency guarantee
is inferred from this short sample.

[Provenance](provenance.json) retains report/source hashes and local raw-public-evidence
checksums. Raw roots are disposable local files, not independent retention or attestation.
Only the JSON reports and provenance are copied into source control/delta delivery. The
fixture's TEST-ONLY private key and trusted-test context pickle are not included. The process
helper receives public verification context and never a signing key. No secrets are reported.

The owner confirmed on 4 December that Upstox intended-use permission and active-market
capture are both pending. Reports do not close either gate. See
[the operating contract](../../paper-operator-preflight.md) for actual inputs, limits and stops.
