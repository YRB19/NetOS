# Synthetic paper-capacity evidence — 3 December 2026

Baseline `4d3caf73e0ade94fafed3b1e4a75da3afe811676` plus the cumulative source delta.
These reports preserve the original observations, including the two failed runs. Each normal
run used 12 cycles, one second idle, a two-second STOP budget, a 180-second total budget and
128 MiB peak-RSS growth allowance. No bound was raised to obtain the final pass.

| Report | Result | Total seconds | Peak-RSS growth bytes | STOP cancellation within two seconds |
|---|---|---:|---:|---|
| [Original](normal-before.json) | FAIL | 31.736 | 173,768,704 | Unconfirmed |
| [Checkpoint reuse only](normal-checkpoint-only.json) | FAIL | 27.970 | 79,151,104 | Unconfirmed |
| [Final cancellation batch](normal-final.json) | PASS | 27.846 | 73,203,712 | 1.045 s |
| [Monitor quota 40](monitor-capacity.json) | PASS: expected refusal | 0.561 | 1,589,248 | Not a STOP profile |
| [Actual risk cap 512](risk-capacity.json) | PASS: expected refusal | 53.583 | 16,941,056 | Not a STOP profile |

Final normal accounting reconstructs read-only, duplicate financial effects are zero, idle
histories are byte-identical and used-account reopening refuses. Quota runs preserve finances
but refuse complete account reconstruction with `account session evidence is incomplete`.
Capacity PASS qualifies refusal behavior only. It does not turn the missing receipt into a
complete history. Final risk/feed journals contain 512 records each after 256 assessments;
the next risk intent refuses before another feed action. No caps were changed.

[Provenance](provenance.json) gives report hashes, final source hashes and raw public-evidence
roots on the qualification host. Passing reports retain relative public-file checksums; these
were checked against the retained raw files before packaging. Failed reports intentionally
lack some success-only fields. Report paths under `/tmp` are local ephemeral evidence,
not independently retained or attested storage. Source-controlled report copies and their
hashes are included in the remediation delta. No private keys are included. TEST-ONLY keys
were temporary and outside the retained output trees.

The final runner fingerprint covers `tools/paper_capacity_soak.py`; `__main__` identifies its
module invocation. Signed fixture configuration in the raw histories binds the exercised
runtime sources. Normal latency was measured in its own run before full-suite testing.
Peak RSS is owner-process high-water growth, not current memory, monitor memory or a leak
measurement. Rates include startup, STOP, reconstruction and cleanup. One host, short
synthetic profiles and explicit limits establish no actual-provider/session/operating rating.

See [the qualification contract](../../paper-capacity-qualification.md) for reproduction,
safety changes, remaining gates and the next bounded experiment. No operating lane is qualified.
