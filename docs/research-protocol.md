# Research protocol — minimum for a valid research run (Slice 5)

A run is valid only if every item below is explicit in the `ResearchConfig` /inputs and
recorded in the artifact. The harness refuses (FAILED artifact) rather than guessing.

| # | Element | How it is specified | Recorded in |
| --- | --- | --- | --- |
| 1 | Data snapshot | canonical `MarketData` list; `data_snapshot_version` is computed from it | `experiment.json` |
| 2 | Strategy version | `strategy.strategy_version_id` (required, non-empty) | `experiment.json`, every trade/decision |
| 3 | Feature version | `feature_set_id` (default Tier-1 context set) | `experiment.json` |
| 4 | Universe | explicit schedule of `PermittedUniverse` (versioned, `effective_from`) | `experiment.json` |
| 5 | Cost schedule | `cost_schedule_version`, REQUIRED, never defaulted | everywhere incl. each `CostEstimate` |
| 6 | Date range | `SplitSpec` (train / [empty] validation / test) + `evaluation_period` | `experiment.json` |
| 7 | Initial capital | `initial_capital`, REQUIRED, positive, INR, ≤ 2 dp, Decimal/int/str (floats rejected) | `experiment.json` |
| 8 | Execution assumptions | `execution_assumption` (`NEXT_BAR_OPEN`), `allocation_cash_buffer`, integer shares, `order_rejection_policy`, `carry_forward_marks`, `max_staleness_days` | `experiment.json` config |
| 9 | In/out-of-sample split | windows strictly separated (shared instant = overlap); OOS requires `strategy_configured_through` < test start if declared | `result.json` contamination_report |
| 10 | Contamination requirements | all guards pass: split separation, configuration cutoff, cost schedule not from the future (or explicitly acknowledged), no observation > decision time or > window end, snapshots stamped `t`, universe effective ≤ `t` | `result.json`, `evaluation_run.json` |
| 11 | Pre-registration | non-empty `hypothesis` and `pre_registered_criteria` (stored; **not assessed** by the harness) | `experiment.json` |

## Rules

1. Define criteria (including what counts as a negative result) **before** looking at results.
2. Keep failed and negative runs; they are first-class artifacts and are never overwritten.
3. Compare only via `compare_runs` / `run_with_baseline` (identical fingerprint, net of costs).
4. Choosing a window, universe or parameters after seeing results voids an out-of-sample
   claim. The harness cannot detect that; declare `strategy_configured_through` honestly.
5. A completed run, a good metric, or a baseline comparison is **not** evidence of profitability,
   validated alpha, or readiness for paper/live use. Multiple-testing correction (ER-4),
   regime-segmented reporting (ER-6) and model-cutoff contamination checks are not yet
   implemented, so no claim of skill may rest on this harness alone.
6. Re-run reproducibility check: same inputs ⇒ identical deterministic artifact digest
   (`digest_of_run_dir`).

## Slice 9 addendum
Free-text pre-registration is superseded for confirmatory runs by `ExperimentProtocol` (docs/statistical-validation.md §1): frozen, hashed, registered before
evaluation, structured criteria only. Exploratory runs are labelled; a reused holdout is never confirmatory.

Closure: confirmatory status is granted only by `ResearchEvaluationService` (statistical-validation.md §11); a caller-supplied registration timestamp or holdout status has no effect.

## Slice 12 addendum
AI-vs-baseline evaluations use a separate frozen specification (`research/ai_eval/spec.py`, write-once registry under `ai_eval_specs/`) and the existing trial ledger and holdout registry (one confirmatory exposure per window). Evidence class caps the outcome at B unless data is real and signals are live-captured with a cutoff before the window. See `docs/ai-vs-baseline-evaluation.md`.

## Independent commit-time evidence (30 November 2026, ADR-33)

Local freeze dates cannot establish prospective commitment. The research, shadow-protocol,
AI-specification and forecast paths now require independent signed time evidence before
granting confirmation. No authority is configured by default. Exploratory/descriptive work
continues with explicit verification and eligibility caps.

The adapter uses [RFC 3161](https://www.rfc-editor.org/rfc/rfc3161.html) receipts and
[OpenSSL verification](https://docs.openssl.org/4.1/man1/openssl-ts/). The operator must
approve an independently operated authority, its public CA bundle, a bundle SHA-256 pin
obtained through a trusted channel, and its numeric TSA policy OIDs. Do not use the generated
test TSA for real evidence. Trust is never learned from a receipt or discovered automatically.

Example operator composition, with an existing `ExperimentProtocol` object `p`:

```python
from pathlib import Path
from research.protocol.registry import protocol_commitment
from research.validity.service import ResearchEvaluationService
from shared.time.attestation import RFC3161Verifier, TimestampEvidence

verifier = RFC3161Verifier(
    ca_file=approved_ca_bundle,
    ca_sha256=approved_bundle_sha256,  # out-of-band trusted pin, not receipt metadata
    policy_oids=frozenset(approved_tsa_policy_oids),
)
proofs = TimestampEvidence(evaluation_root, verifier)
commitment = protocol_commitment(p)
Path(query_file).write_bytes(verifier.query(commitment))
```

Deliver the TSQ to the approved authority outside this offline workflow and retain the TSR
response. This is an operator action, not an automatic network request by NetOS. Then:

```python
proof = proofs.attach(commitment, Path(response_file).read_bytes(), p.split.test_start)
# Begin evaluation after proof.latest; its receipt must precede both window and start.
service = ResearchEvaluationService(evaluation_root, time_evidence=proofs)
# Supply the same approved policy to later build_verified_report(..., time_evidence=proofs).
```

Evidence lives in `commit-time/<commitment-digest>.json`, with a stable attachment lock.
Different receipts cannot overwrite an attached receipt. Readers recheck signatures, exact
content, current pinned trust, policy and deadline; saved verification flags or local dates
are not proof. The signed time plus accuracy must be strictly before the applicable window.
Missing accuracy fails closed. Queries omit nonce deliberately: this is proof of content
existence, not request freshness. Reusing proof for identical content does not change its
time bound.

Generate other descriptors through these public helpers:

- Shadow protocol: `ConfirmatoryProtocolRegistry.commitment(p)` before `p.window_start`.
  Construct with `time_evidence=proofs`. `freeze` writes a local snapshot;
  `check_no_drift` and `confirmatory_verdict(..., registry=registry)` enforce eligibility.
- Prediction: `LedgerReader(...).views()[i].commitment()` before `record.valid_from`.
  Each correction has a new event hash. `original_commitment()` and
  `OutcomeEvaluator.evaluate_originals` retain an original-forecast audit after amendments
  or invalidation. Supply `time_evidence=proofs` to the evaluator. Descriptive scoring and
  timing-verified counts are separate; neither automatically establishes confirmation.
- AI comparison: `FrozenSpecRegistry.commitment(spec)` for the experiment, plus
  `signal_commitment(spec, signal.to_payload())` for every primary-arm signal before its
  decision timestamp. Supply `time_evidence=proofs` to `tools.ai_vs_baseline.run_evaluation`.
  Retrospectively generated or replayed signals cannot acquire pre-decision receipts now.

OpenSSL checks certificate validity at verification time. Online revocation, archival
validation, public delivery, completeness of alternative experiments and production trust
rotation remain separate open contracts. Stop confirmation if any required proof, exact
hash, pin, allowed policy, signed accuracy or deadline fails. No approved independent
authority or real prospective receipt has been configured by this implementation batch.

