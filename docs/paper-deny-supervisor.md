# Deny-only external paper supervision (ADR-53)

This opt-in runtime component adds an independent local POSIX monitor to the fresh paper
path. It is exercised with synthetic accounts and disposable processes. It does not qualify
an operating market-data lane or select real account identities, signing keys or limits.

## Signed provisioning and composition

1. Provision a canonical, existing, separate receipt directory. It must be outside the
   ledger, operator-control and account-registry trees. Retain its contents independently.
2. Build `simulation.paper_supervision.supervisor_policy` with explicit `progress_timeout`,
   `response_timeout`, `max_checks` and `channel_id`. The descriptor pins the root device/inode
   and implementation source. No production defaults are supplied. The response bound must
   be below the progress bound; the heartbeat interval must be below the progress bound,
   which must fit within the dispatcher action bound. Count every protocol exchange,
   including bootstrap, watchdog and final acknowledgment, when selecting capacity.
3. Include that descriptor as `supervision_policy=` in `dispatcher_policy(...)`. This
   produces `paper-dispatch-policy-v3`. Bind the actual configuration, obtain operator
   authorization for its hashes, and provision the ordinary fresh ledger/account mapping.
4. Call `launch_supervisor(identity, policy)` for that exact signed identity. Pass its
   `channel` as `supervision=` to `PaperDispatcher`. Keep the monitor context alive around
   the dispatcher context/lifetime; close the dispatcher first, then the monitor.

The launcher starts `sys.executable` with the importable module from the configured Python
installation/checkout and passes a public binding plus one inherited anonymous-pipe endpoint.
There is no public listening socket, supplied signing key, broker object or account/ledger
lease. Same-user code and inherited environment/filesystem access are not OS isolation.
Deploying distinct OS identities, protected roots and a restricted environment remains an
operator/deployment responsibility. The launcher does not adopt arbitrary external PIDs.

The channel is process-bound and can be claimed once by one session and one sampled clock.
Forked claims reject the PID mismatch before touching inherited thread locks.
Omitting it cannot reuse a signed v3 configuration. Direct `FreshPaperSession` construction
also requires the bound capability at startup and every permission boundary. Legacy v2
sessions remain usable only with their own newly bound compatible artifacts and cannot
claim external supervision. Source/configuration changes do not upgrade old grants or
rewrite historical evidence. Used account/session claims still cannot reopen.

## Permission and liveness semantics

Each bounded length-prefixed JSON request contains the binding hash, exact next sequence,
random challenge and kind. Only the digest of that exact request acknowledges the exchange.
Replayed/malformed/cross-session responses, duplicate JSON fields, oversized/trickled frames,
wrong sequences, EOF, response timeout or contention beyond the response budget poison the
channel. Later messages cannot clear the failure. The transport serializes worker/watchdog
requests; it does not create an additional broker writer.

The monitor measures progress with its own OS monotonic clock. BEGIN starts one absolute
action deadline. CHECK, IDLE and further progress cannot extend that active deadline. END
is accepted only for an active action; overlapping BEGIN and unmatched END deny. Idle
watchdog progress can refresh an idle progress bound. The owner retains its stricter sampled
UTC/injected/OS deadlines, signed authority, STOP, expiry, quote, risk, sizing and accounting
checks. A monitor acknowledgment is an additional necessary condition, never an execution
grant or a replacement for these checks.

Owner permission checks exchange progress before reading current controls. Final evidence
acknowledgment checks the monitor, completes END, then rechecks permission and the owner's
original budget. Monitor loss after a commit preserves `outcome_may_exist=True`, existing
effects and incomplete evidence. Only the lease-owning worker attempts safety cancellation.
A stalled process cannot be made safe by borrowing its lease; killing it does not establish
cancellation. No automatic restart, account reset or recovery permit exists here.

Signed v3 DISPATCH receipts include the owner's exact CHECK challenge/acknowledgment.
Read-only reconstruction validates binding, canonical shape/digest, positive integer sequence,
capacity and strictly increasing recorded checks, in addition to the existing clock/window
checks. Watchdog/unrecorded final checks account for valid sequence gaps. These hashes are
local observations, not signatures or independent timestamp attestation. Reconstruction
alone does not prove a terminal monitor receipt exists or grant execution; inspect and retain
monitor evidence separately.

## Independently retained denial observations

Before the first acknowledgment, the monitor exclusively creates and fsyncs `start.json`
and its directory with the exact binding. A used root cannot restart even after failed
bootstrap. On timeout, invalid progress, capacity, disconnect, DENY or CLOSE, it exclusively
creates/fsyncs `denial.json`, then closes the channel. A partial/failed write never produces
a successful terminal protocol acknowledgment. Files are bounded to 16 KiB and never pruned,
rotated, overwritten or removed. CLOSE/DENY are terminal requests and intentionally receive
no success acknowledgment. `OWNER_CLOSED` means the channel-close request was observed;
it says nothing about process death, broker state or accounting completion.

`inspect_denial(policy, identity)` reads bounded regular files without mutation and validates
schema, checksums, binding, root identity and terminal reason. It returns immutable evidence
with `cancellation_confirmed=False` and `execution_reopen_allowed=False`. Missing/corrupt or
unsafe receipts refuse inspection. Checksums are integrity checks within trusted storage,
not authentication against same-user rewriting or coherent rollback. If the monitor dies
before writing, EOF/timeout still fences the owner, but no durable denial is invented.

## Qualification and next gate

Tests cover successful fills/duplicate conservation and account reconstruction, operator STOP,
monitor death/suspension, active deadline despite watchdog progress, replay and malformed
transport, capacity, root replacement, failed/unsafe receipts, post-commit uncertainty, direct
composition refusal and rechained receipt tampering. A runtime monitor outside the stopped
owner retains denial while the kernel-confirmed SIGSTOP owner holds both account/ledger locks;
resumption refuses success. Killing a partial-fill owner produces a disconnect observation,
not cleanup or reopening. All accounts, keys, input data and child processes are disposable.

Production isolation, independently retained current receipts, trusted clock/key/root setup,
coherent rollback/recovery policy, operating capacity, host sleep/reboot/power loss and actual
provider sessions remain open. See `remediation-progress.md` for exact checks and scope.

Next experiment: run a bounded synthetic soak through this exact composition, measuring
request/event rates, journal bytes, monitor capacity and STOP latency against explicit test
bounds. Stop on lost receipts, duplicate effects, resource growth beyond the configured cap,
unacknowledged STOP represented as committed, or any used-session reopening. This prepares
capacity/runbook decisions; it does not choose production limits or authorise market operation.
