# Prospective SUNPHARMA REST clock evidence

This is a read-only diagnostic collector, not a paper trading session. It closes
the missing evidence-collection path without relaxing the [clock contract](upstox-clock-contract.md).
It requires the existing private-use permission record and reads credentials only
from `UPSTOX_ANALYTICS_TOKEN` in the invoking process environment. Configure that
privately in a local terminal; never paste credentials into chat or repository files.
The Codex process does not inherit variables subsequently set in another Terminal.
Run the collector in the same terminal where the token is supplied. This wrapper
prompts without echoing or putting the token in a command argument or shell history,
passes it only to the child process environment, and unsets it when that shell exits.

From the repository root, use the private prompt below and a fresh
absolute output path in an existing private directory. This reference command uses
15 December 2026; change the date consistently for the actual eligible session.
Start prospectively before the 09:15 IST opening range. A late start cannot recreate
when earlier candles became available. This twenty-minute collection is a clock
diagnostic and cannot cover a complete trading/closeout rehearsal.

```zsh
/bin/zsh -f <<'NETOS_PRIVATE_CAPTURE'
set -euo pipefail
set +x
umask 077
cd /Users/yoboxo/Developer/NetOS
trap 'unset UPSTOX_ANALYTICS_TOKEN' EXIT
read -r -s 'UPSTOX_ANALYTICS_TOKEN?Paste the analytics token locally (hidden): ' </dev/tty
printf '\n' >/dev/tty
export UPSTOX_ANALYTICS_TOKEN
build/dependency-qualification-20261212/dev-314/bin/python -m tools.upstox_clock_evidence capture \
  --project-root /Users/yoboxo/Developer/NetOS \
  --out /Users/yoboxo/Developer/NetOS/build/feed-clock-evidence-20261214/SUNPHARMA-20261215-rest.ndjson \
  --instrument-key 'NSE_EQ|INE044A01036' --instrument-id SUNPHARMA \
  --session-open 2026-12-15T09:15:00+05:30 \
  --cycles 600 --interval-seconds 2 --timeout-seconds 2 \
  --max-response-bytes 1048576 --max-capture-bytes 134217728 \
  --max-clock-divergence-us 100000
NETOS_PRIVATE_CAPTURE
```

The collector issues only fixed HTTPS GET requests: market status, full quotes V3,
and current-day one-minute candles V3, in that order per cycle. Maximum 1,800
requests per run; cycle intervals are at least two seconds, with no catch-up burst.
Each request can delay subsequent requests. These bounds do not account for other
programs sharing the account’s [rate limits](https://upstox.com/developer/api-documentation/rate-limiting/).
There is no retry on HTTP errors (including 429), redirect forwarding, order client,
credential-file lookup or appending to an old capture. Successful response bodies
are checked for credential reflection before retention. HTTP error bodies and
headers are discarded; safe numeric status remains in the refusal footer.

Capture stops on size bounds, request refusal, clock regression/divergence or a
recording failure. An interrupted capture without a footer fails inspection.
Inspect the result offline, even when collection ended blocked:

```bash
build/dependency-qualification-20261212/dev-314/bin/python -m tools.upstox_clock_evidence inspect \
  --capture /Users/yoboxo/Developer/NetOS/build/feed-clock-evidence-20261214/SUNPHARMA-20261215-rest.ndjson \
  --as-of 2026-12-15T09:31:00+05:30 \
  --report /Users/yoboxo/Developer/NetOS/build/feed-clock-evidence-20261214/SUNPHARMA-20261215-asof0931.json
```

Omit `--as-of` for all retained observations. Inspection exits **2**, including
successful inspection, because it never grants feed qualification. Output files
are exclusive-create mode 0600. Existing captures/reports are never overwritten.

Only responses ingested by the cutoff contribute observed values. A candle must
have ended before its request started. Unchanged observations retain their first
availability; changed versions receive new availability. Later revisions never
replace an earlier decision’s information. Source publication remains null,
source finalization false, and adjustment status unknown. Response generation,
last trade, status change, local receipt and ingestion are separate clocks; none
is silently promoted to source book update time. CAS status is retained separately
from segment status. Hash chains detect inconsistent bytes, not forged timestamps
or an unsynchronized host clock.

Before execution, retain authoritative provider clock/finalization semantics,
implement only that explicit source contract, and test it through the actual
execution composition. Then qualify a prospectively selected input schedule,
status, capacity, operator isolation, signed configuration and recovery/STOP
rehearsal. Stop if any required source fact remains ambiguous. No existing raw
recording or REST observation has been promoted into executable feed evidence.
