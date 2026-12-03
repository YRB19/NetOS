# Bounded synthetic capacity and STOP qualification

Evidence date: 3 December 2026. Checkout baseline: `4d3caf73e0ade94fafed3b1e4a75da3afe811676`
plus the cumulative remediation delta. ADR-54. Phase 3 remains **PARTIALLY COMPLETE**.

## Reproduce the engineering experiment

Use the development checkout, its existing pytest dependency and OpenSSL. The tool does not
accept a provider, existing account, private key or credential path. It creates disposable
synthetic controls, account and ledger roots, signs TEST-ONLY permissions, runs the actual
v3-supervised dispatcher and retains public journals. Its temporary private key is generated
outside the output tree and deleted after owner/STOP-writer cleanup. Existing output refuses;
there is no reset, pruning, capacity increase, automatic restart or used-account reopening.

```bash
.venv/bin/python -m tools.paper_capacity_soak \
  --out /tmp/netos-paper-capacity-NEW \
  --scenario normal --cycles 12 --idle-seconds 1 \
  --stop-budget-seconds 2 --max-wall-seconds 180 \
  --max-peak-rss-growth-mib 128 --supervision-checks 10000
```

Every bound is required explicitly. These numbers are synthetic acceptance settings, not
approved operating defaults. The normal profile repeatedly assesses observations, captures
quotes, derives features/decisions, submits through risk/sizing, partially fills and replays
the same quote. Five actions form a cycle. Fixture UTC/source time advances independently of
OS-monotonic measurements. Frozen-time capacity profiles perform assessments only.

The idle interval must leave financial/accounting journal bytes unchanged. A separate
TEST-ONLY STOP writer records commitment; observation polls every 5 ms for the watchdog's
automatic fence and original-owner cancellation without manually pulsing it. A requested
STOP is not a committed STOP. The report keeps request-to-commit/fence/cancellation times;
commit-to-fence observations can be negative if the writer is scheduled after the owner.
Cleanup never changes an unsuccessful measurement into a pass. Closed normal histories must
reconstruct read-only with identical bytes; used accounts must refuse another writer.

## Measured defect and remediation

The original 12-cycle/60-action profile failed the same two-second STOP and 128 MiB growth
bounds: 31.736 seconds total, 173,768,704 bytes peak-RSS growth and cancellation unconfirmed
within the STOP budget. New checkpoint regression tests reproduced duplicate writes.
Reusing an identical current settlement checkpoint after ownership/disk validation reduced
measured growth to 79,151,104 bytes in the intermediate run, but STOP still failed.
Both failed reports are retained alongside the passing report; they remain failures.

The final fix also records owner-only `CANCEL_ALL` as one durable broker INTENT/EFFECT pair,
then reconciles lifecycle/portfolio state. Existing per-order safety checks remain. It books
no fills, expires no orders and grants no risk permission. Broker policy is now
`durable-governed-paper-v2`; actual configuration binds broker and settlement source too.
Provision new signed artifacts for the new code; historical artifacts are not upgraded.
Existing v1 histories need their matching v1 reader; the new configuration refuses them
rather than migrating or silently interpreting them as v2.
A mid-batch exception leaves an open intent and poisons the session. Fresh read-only recovery
refuses that uncertainty. No journal limits, fee assumptions or financial policy were raised.
The shared atomic JSON serializer was measured and left unchanged.

Final normal result: **PASS**, 12 cycles/60 actions in **27.846 seconds** (2.155 actions/s,
including startup, STOP, reconstruction and cleanup). STOP commitment **0.041 s**, observed
fence **0.090 s**, confirmed cancellation **1.045 s**. Peak-RSS growth **73,203,712 bytes**;
11 fills; zero duplicate financial effects; idle journal bytes unchanged. Account inspection
completed read-only and used-account reopening refused. These are one-host observations,
not a worst-case latency guarantee, session throughput rating or leak measurement.

`ru_maxrss` is a process high-water mark: the report measures its increase from before
fixture startup through cleanup, including reconstruction. It is not current RSS and omits
monitor-process memory. Python/platform and implementation fingerprint are retained.

## Capacity refusal profiles

Repeat with a new output root each time:

- Monitor boundary: `--scenario monitor_capacity --cycles 50 --supervision-checks 40`,
  keeping the other explicit bounds above. Exhaustion must retain terminal `CAPACITY`,
  fence the owner, preserve finances and refuse complete-account inspection/reopening.
- Actual risk journal boundary: `--scenario risk_capacity --cycles 260
  --supervision-checks 100000`, with the same other bounds. The existing 512-record risk
  cap must be reached and the next intent refused. Finances must remain unchanged.

Capacity PASS means the expected refusal occurred. An incomplete account receipt stays
incomplete; it is never relabelled as reconciled accounting. No rollover/migration policy is
introduced. The normal profile records broker, settlement, feed, risk and account byte/record
usage against their actual runtime caps. It does not saturate every journal, qualify a full
trading day, or estimate an operating envelope by extrapolating these small samples.

Dated JSON reports and provenance: [qualification evidence](qualification/2026-12-03-paper-capacity/README.md).
Exact configured test/static checks: [remediation progress](remediation-progress.md).

## Next experiment before the first bounded paper session

Prepare an operator-bound first-session preflight using the actual proposed host, account
registry, independent retained minima, verification key and receipt roots. Record their trust/
permissions and choose the instrument set, risk limits, duration, dispatch count, latency and
storage headroom explicitly; obtain the corresponding signed authorization outside runtime.
Keep used-session execution reopening blocked. Demonstrate first-start, STOP, close and
fresh-process read-only reconstruction under that envelope before enabling an unattended run.

The Indian pilot uses the internal paper broker; an external paper broker is not a prerequisite.
Actual feed permission and active-session capture semantics are still unqualified here. Check
those separately for the chosen source before connecting it. History/corporate actions and
economic evaluation remain required for strategy claims; this plumbing experiment supplies
neither market profitability evidence nor paid-service approval.

Stop the pilot on a missing/unsafe receipt, cap/headroom breach, unknown order/account state,
stale or malformed required data, duplicate financial effects, financial mismatch, STOP
latency breach or unconfirmed cancellation. Preserve evidence and reconstruct read-only;
never restart the used account to clear the failure. Host/process isolation, independent
retention, coherent rollback and actual provider rights are external operating gates, not
properties established by this synthetic run.
