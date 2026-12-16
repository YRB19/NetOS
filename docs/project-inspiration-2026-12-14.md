# Project inspiration from owner references — 14 December 2026

The owner supplied these four Instagram posts as inspiration for NetOS. Review their
public captions and representative visible video frames in the browser on this date.
The text browser cannot open them; the interactive browser can. This is a reference
intake and implementation brief, not a full video transcript, repository audit or
verification of the creators' performance, speed, popularity or licensing claims.

## Reference map

| Owner reference | Observed idea | Proposed application in NetOS |
|---|---|---|
| [iclosegreen — modular quant tools](https://www.instagram.com/p/DcgZhLyiZ3o/) | A collection of forecasting, portfolio, execution and research tools with separate responsibilities. | AI proposes a research hypothesis or forecast; existing deterministic risk, sizing and governed execution retain their separate jobs. Evaluate optional libraries one at a time against a measured gap. |
| [fidetolabs — backtesting dashboard](https://www.instagram.com/p/DcYD0IRSdTd/) | A compact dark dashboard for testing a declared hypothesis, with performance summaries and an equity chart. | Extend the existing Command Centre with an experiment evidence view: hypothesis, frozen inputs, baselines, costs, drawdown, trial count, failures and uncertainty beside the chart. |
| [berttrading — market-analysis skill](https://www.instagram.com/p/DcRZLiegCdz/) | A reusable AI-assisted workflow for producing a concise market review. | A read-only market brief from permitted observations and existing research artifacts, with source/time links, coverage and missing-data labels. Bound it to the selected universe; never label partial coverage as the entire market. |
| [seb.ai — simulated-agent competition](https://www.instagram.com/p/DcfjMlJvTvL/) | Paper portfolios compared on a shared leaderboard. | A private comparison of frozen strategy versions under the same inputs, capital, costs, clocks and execution conventions. Keep invalid, failed and nonflat runs visible; comparable outcomes are required before ranking. |

The first caption describes six tool categories without identifying their repositories.
Do not infer exact projects from those descriptions. The fourth caption's repository
popularity and license observations are unverified creator claims. Resolve the actual
repository and its current license before evaluating any code adoption. No copying,
installation, account signup, comments, direct messages or external agent registration
is performed during this intake.

## Fit with the current implementation

NetOS already has useful foundations for these ideas:

- [Command Centre](../frontend/public/command.js) and [existing console views](../frontend/public/views.js):
  stage traces, recorded equity/drawdown and research views. Extend this frontend.
- [Paired ORB-15 evaluation](orb15-evaluation.md) and
  [comparison implementation](../research/orb15_evaluation.py): ORB-15, cash and a fixed-time
  entry arm using the existing research or simulation harness. That fixed-time arm is not
  a market-index benchmark. Existing input/execution qualification limits still apply.
- [Experiment protocol](../research/protocol/protocol.py) and
  [trial ledger](../research/trials/ledger.py): declared acceptance criteria, holdout and
  attempt records. Show failures and exclusions alongside successful results.
- [AI evaluation reporting](../research/ai_eval/report.py) and
  [attribution](../research/ai_eval/attribution.py): distinguish forecast information from
  changes in actual trades. Confidence-only output cannot establish incremental trading P&L.
- [Product direction](product-direction.md): AI-accessible research on this Mac, existing
  frontend, internal paper broker and INR 10,000 virtual capital are already the direction.
  A connected AI/MCP research session remains unimplemented/unqualified by this intake.

These are implementation foundations, not evidence that an inspiration-derived feature
has shipped or that a strategy works on qualified market data.

## Concrete design brief

For the existing Command Centre, organize the proposed evidence view around one selected
experiment/session:

| Area | Information to show | Acceptance condition for a later implementation |
|---|---|---|
| Session header | Recorded replay, synthetic, observation-only or paper-session mode; source freshness; run/version identity. | Mode and readiness come from recorded evidence; absent evidence stays unknown. |
| Market brief | Selected universe, observation time, source links, relevant changes and missing inputs. | Every factual statement traces to an available permitted input; missing/stale observations cannot become a trade recommendation. |
| Experiment summary | Hypothesis, declared window, frozen input identity, strategy versions, baselines, cost basis and previous attempts. | The selected protocol and artifact identities remain inspectable; no silent parameter search or discarded failures. |
| Comparison view | Equity, drawdown, booked fees, net outcome, samples and uncertainty where defined. | Only comparable arms are juxtaposed as a performance comparison. Failed/nonflat results retain null net outcomes and their positions/failures. Unavailable uncertainty stays unavailable. |
| Decision detail | Candidate, risk verdict, sizing, order/fill and reconciliation trace. | The UI explains the recorded path; it has no execution authority. |

A polished chart must preserve the difference between synthetic engineering results,
unqualified exploratory data and an actual governed paper-session record. A leaderboard
should present costs, drawdown, independent decision counts and qualification status
beside any return. Do not pool incompatible dates, currencies, universes or policies.
Do not auto-promote a recent winner or let a self-modifying model alter session policy.

## Priority and smallest next increment

The immediate objective remains the first qualified private paper session. Keep hosted
CI qualification, actual permitted finalized-bar/book evidence and approved operator
rehearsal on that path. These references add no prerequisite for that first session.
Public publication of the prepared ADR-72 branch remains separately awaiting approval;
this request for inspiration does not authorize that publication.

The first inspiration-derived increment should be a **read-only experiment comparison
view in the existing console**, reusing the existing paired report instead of adding
another backtester. Start with a retained synthetic report to verify display correctness;
label its evidence class and include an intentionally failed/nonflat arm. Stop if the UI
ranks incompatible runs, hides failures, manufactures missing metrics or mislabels readiness.
Qualified actual-data evaluation remains a separate step.

Next consider a bounded market brief and a private strategy comparison table. Optional
foundation models, optimizers, additional execution engines and agent marketplaces stay
in the research backlog until a concrete need and a baseline experiment justify them.
Adopting a new engine or model does not resolve source rights, operator authority or
execution qualification. This intake changes documentation only and closes no remediation
gate. No dependency, strategy, risk limit, account setting or runtime behavior changes.

## Owner follow-up constraint — 14 December 2026

The owner accepts these additions conditionally on preserving the original project target.
Keep the research and first private paper-session priorities above; this is no approval
for a replacement trading engine, broader asset universe or autonomous policy changes.
The owner also requires blind backtesting: the unfinished candle's final close must remain
unknown to a decision within that candle. Apply the
[blind backtesting contract](blind-backtesting.md) and its cross-harness regressions before
presenting experimental results as evidence of a causal strategy.
