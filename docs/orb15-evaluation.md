# Paired offline ORB-15 evaluation — ADR-61, 10 December 2026

The existing research and simulation harnesses now support a reproducible single-session
comparison. This is an engineering facility; no permitted actual-data trial or paper session
has run. The owner confirms on 10 December that permitted intraday history and recorded
quote/book-time evidence are **still pending**. Structural validation cannot establish those
rights or independently verify source clocks. The original frontend is unchanged.

## Declared experiment

`research.orb15_evaluation.run_orb15_comparison(harness, config, bars, universes, ...)`
runs three fresh strategies through the supplied existing public harness:

| Arm | Entry selector | Shared constraints |
| --- | --- | --- |
| `orb15` | First completed close above the frozen first-15-minute high | Explicit source, range-low stop, actual-weighted-entry target, exposure/reserve/scenario caps, costs and later-book execution |
| `cash` | No candidates or trades | Same capital, dataset, clocks and declared evaluation window; no cash interest model |
| `first_close` | First completed close after the opening range, even without breakout | Same bracket, caps and execution as ORB; invalid geometry or missing source data still fails |

The fixed-time arm is a deliberately simple entry-selector baseline, not a broad-market
index or buy-and-hold benchmark. It can select earlier than ORB; its signal, quantity and
bracket may therefore differ. It uses `FirstPostRangeSpec`, with a distinct contract and
strategy identity. The original screen's default rule, output and identity are retained.
The strict general-purpose `compare_runs` still refuses different intraday policies;
this dedicated paired report explicitly declares the sole policy difference.

The same input dataset/version, universe schedule, capital, shared cost model, execution
policy and optional pipeline configuration bind the pair identity. Changing source revisions
or quotes changes that identity. Each arm has its own run identity and artifact digest.
The report checks input identity after every run and suppresses comparisons on mutation.
Pipeline calls preserve risk/sizing, journal requirements and refusal evidence. Successful
pipeline tests use an explicit test-only in-memory journal; it grants no operating authority.

## Structural checks and scoring

`inspect_intraday_inputs` uses the existing config and replay validators without orders.
It requires known completed-minute availability and eligible later books, including an
entry book after the actual selected ORB signal (or the first baseline decision if no
breakout) and a book strictly after square-off through the flat deadline. A quote at the
decision time cannot fill that decision. Replayed packets do not add book capacity.
Book arrivals are indexed by receipt clock to avoid scanning every packet at every cycle.

`INPUT_CHECKS_PASSED` means only that these declared structural requirements pass. Rights,
independent clock review, calendar/session/instrument/finalization qualification and market
liquidity representativeness remain separate. All reports retain `data_qualification:
NOT_ESTABLISHED`, `execution_authorized: false`, `operating_qualification: false` and
`profitability_established: false`. Synthetic labels yield `SYNTHETIC_ENGINEERING`; other
declarations yield `UNQUALIFIED_INPUT_EXPLORATORY`, never a qualified actual-feed class.

Net P&L is ending cash minus initial capital **only for completed, confirmed-flat runs**,
including actual booked transaction fees. It adds no hypothetical liquidation charges.
Failed/unflat arms remain in the report with failure details and positions; their net
session is null, not a zero return. Any failed arm or input check makes the pair incomplete
and comparisons null. Report pipeline risk vetoes separately; a completed no-trade result
does not demonstrate execution or signal skill. Gap losses remain uncapped by the modelled
scenario budget. This facility assesses neither statistical significance nor economic merit.

## Canonical file entry point

From the existing checkout and environment, with an explicitly prepared private input:

```sh
.venv/bin/python -m tools.research_orb15_comparison \
  --input /absolute/private/session-input.json \
  --out /absolute/private/new-comparison-directory
```

There is no synthetic-demo switch, provider connector, credential lookup, broker activation
or proposed default session policy. The CLI uses research accounting only. Its input schema
is `orb15-comparison-input-v1`, with exactly these top-level fields:

| Field | Representation |
| --- | --- |
| `schema` | Exact version string above |
| `run_config` | Existing `research.harness.config.config_payload(config)`; explicit intraday ORB-15 policy/plan and split |
| `observations` | `VersionedObservation` dictionaries with canonical `market_data`, `revision`, `available_at`, `basis`, optional `note` |
| `quotes` | Canonical `QuoteObservation.to_dict()` records, preserving book time/basis and provenance |
| `universe_schedule` | Objects with `instrument_ids` and UTC `effective_from` |

Use ISO UTC-aware timestamps, enum value strings, decimal strings for policy/plan decimals
and integers for quantities. Prices may be JSON numbers or numeric strings. Boolean prices
or quantities are refused. No receive/ingestion timestamp is substituted for unknown book
time or source availability. Unknown/malformed input fails without granting qualification.
`tests/remediation/test_orb15_evaluation.py` contains the exact canonical serialization
example using manufactured inputs; it is not an approved actual session configuration.

The CLI creates a new directory with mode 0700 and refuses an existing destination. It
writes all three results through the existing artifact store plus `comparison.json`, with
input SHA-256, deterministic report hash and inner comparison hash. Exit 0 means a complete
accounting comparison; exit 2 means failed/incomplete input or results. Inspect arm status,
vetoes and failures even on exit 0. Artifacts contain market/configuration details; retain
them only within the separately established data-use and operator-retention scope.

## Next experiment and stop criteria

First obtain permitted canonical intraday bars and recorded executable-book evidence, and
qualify instrument mapping, calendar/session, availability/finalization and book-clock
semantics. Pin one instrument/session and all research settings before viewing outcomes;
record earlier data exposure and every attempted/failed trial. Run this CLI into a fresh
private artifact root and review all three net results and vetoes. One session remains an
exploratory accounting experiment. Confirmatory claims need independent commitment,
untouched evaluation data, an appropriate sample and uncertainty/cost analysis.

Stop on unknown rights or timing/session evidence, missing/late required bars, changed
prefix/inputs, invalid books, risk or budget failure, missing journal, or an unfilled exit.
Do not infer permission or promote a strategy from a complete report. Actual-feed/governed
internal-paper composition, approved numeric operator policies, host/retention/recovery
qualification and AI/MCP research access remain separate open work. The audit is incomplete.
