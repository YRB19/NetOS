# Actual-data connection and original-frontend checks — 4 December 2026

[Verification summary](verification.json) records actual provider connection results,
capture counts/hash, the reproduced auction boundary, preservation and final checks.
This is real-provider connectivity evidence with bounded engineering verification;
it is not a profitable strategy or a completed paper-execution session.

Upstox status/quote requests returned 200, and the private 60-second V3 capture yielded
11 frames and 10 quotes. The original mapper inferred REGULAR while an unmodelled CAS
field was present. Three regressions reproduced that defect. Configuration v2 now fences
unmodelled MarketInfo extensions UNKNOWN for the mapper lifetime; later partial segment
updates cannot restore regular permission. The same real capture yields ten UNKNOWN quotes.
Groww's authentication check returned 403. Credentials and raw provider captures are excluded.

The original NetOS entry HTML and stylesheet match pre-change `749edd5`. Its existing
command-centre application, role tiles, ring, menus and recorded-run views are used.
All 66 original `.demo-artifacts` files remain byte-identical. The originally added
standalone live page was the wrong UI choice; its three files are deleted. Explicit
historical views retain synthetic/replay labels; actual observations have independent
provider provenance. Five run-list entries remain accessible. The loopback server is
reconnected to the original artifact root; the bounded collector has finished and labels
its snapshot stopped. The provider now reports NORMAL_CLOSE.

Checks:

- Initial new regression module: **3 failed, 4 passed** before the session fence fix.
- Targeted new/mapper/feed/console/recovery run: **132 passed + 4 subtests / 15.62 seconds**.
- Final configured backend suite: **2,281 passed + 115 subtests / 373.48 seconds**.
- Existing three frontend suites plus four new integration cases: **47 passed**.
- Import graph: **0 violations**. `mypy domain shared`: **46 files passed**.
- Two new/modified observer/test files pass scoped Ruff lint/format. Existing mapper/server
  retain 35 E501 and one I001 finding, compared against externally committed `b310e8e`:
  **zero new findings**. Global lint/format were not rerun; existing debt remains open.
- Browser: actual command-centre page rendered; original stage interaction verified.
  The first integration render exposed a missing `kv` import, fixed before final tests.
  A new regression now covers rendering the actual mode through the application controller.
- `git diff --check`, original-artifact preservation, source hashes and original entry/style
  hashes pass. Python 3.14.6 / Node 20.20.2; no Python 3.12, wheel or operating qualification.

Starting HEAD 749edd5 advanced externally to b310e8e during this work. No agent git commit,
push, deployment, provider-support message, real order, actual operator grant or credential
rotation occurred. The provider authentication check reused existing credentials only.

Source contract, local commands and stop criteria: [actual market observation](../../live-market-observation.md).
The cumulative source archive includes explicit deletions for the standalone live page;
the adjacent hash and archive manifest cover the delivered bytes. Actual raw records stay
in the ignored local artifact root and `/tmp`, outside the source delivery.
