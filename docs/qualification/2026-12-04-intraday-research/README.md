# Intraday feasibility evidence — 4 December 2026

Starting checkout `749edd578f98a769a086ab1e832395432c4e80c7` with the preceding dirty
operator-preflight work preserved. This evidence is **SYNTHETIC_ENGINEERING** and proves
only the exercised signal timing, data rejection, affordability and report behavior.

```bash
.venv/bin/python -m tools.research_intraday_candidate --synthetic-demo \
  --out docs/qualification/2026-12-04-intraday-research/synthetic-feasibility.json
.venv/bin/python -m pytest -q tests/remediation/test_intraday_research_screen.py
```

The first command requires a new output path; use a different path to reproduce it.
The retained [report](synthetic-feasibility.json) contains consumed canonical observations,
availability/revision evidence, hypothetical shared-cost scenarios, input hash and selected
source hashes. The 49-share scenario loses ₹88.5345 at the stop reference with 10 bps
adverse slippage per leg, and ₹103.27125 at 25 bps. These are modelled hypothetical
changes, not returns, fills or expected losses. No P&L run or profitability test took place.

New regressions cover completed-bar timing; missing/late/unknown/premature data;
adjusted/wrong-source/zero-volume/off-tick bars; revisions before/after each frozen
deadline; future poisoning; fee-inclusive cash/loss affordability; session isolation;
invalid assumptions; refusal to bypass existing intraday execution restrictions;
reproducibility; declared input staying unverified; retained failures and no overwrite.

The first test collection had an invalid decorator terminator, corrected before tests
could run. The first lint run found a loop-closure binding and formatting issues, fixed
without suppressions. An unrestricted scoped mypy run also reported five imported legacy
errors in `research/harness/jsonio.py` and `research/contamination/point_in_time.py`;
these files were preserved. New-module checking with `--follow-imports=silent` passes;
that narrower result is not a clean transitive research typing claim.

Complete final commands/counts and preservation observations are in [verification.json](verification.json).
No Python support/fee/packaging policy changed; Python 3.12, clean-wheel install, actual
history/feed, host sleep/reboot, external retention and operating qualification are untested.

The owner-approved direction and unapproved numeric draft are separate in
[the operator proposal](../../operator-paper-session-proposal.json). The next engineering
experiment and explicit stop criteria are in [the research protocol](../../intraday-research-proposal.md).
