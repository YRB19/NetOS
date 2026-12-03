# OS elapsed-time fencing and process supervision qualification (ADR-52)

ADR-53 adds an opt-in runtime denial channel after this historical qualification batch;
see `paper-deny-supervisor.md`. Operating qualification remains open.

This batch exercises independent process supervision with disposable synthetic owners and
adds missing owner-side OS-clock deadlines. It does not install a production supervisor,
provision a real account/key, authorize reopening, or qualify an operating paper lane.
Phase 3 remains PARTIALLY COMPLETE.

## Reproduced gaps and changed contract

With injected UTC and monotonic clocks held constant, the owner previously relied on the
caller or watchdog getting scheduled to fence real elapsed-time overruns. Suspending the
whole process also suspends those threads. Four initial contract tests reproduced missing
owner budget checks, slow permission/market validation, and frozen-clock active-age checks.
A later process test reproduced an idle heartbeat gap, and a slow-heartbeat test showed
that a delayed probe could renew frozen injected time. A separate regression reproduced
successful acknowledgment after a slow final local evidence commit.

`paper-dispatch-policy-v2` now binds `system_clock="time.monotonic"` and the changed dispatcher
source into the signed data artifact. Provision/sign the actual v2 policy before constructing
a fresh session. Old policies cannot silently authorize this implementation. Existing
artifacts are not rewritten, re-signed, migrated or reopened; current reconstruction requires
the matching configured implementation and policy, rather than upgrading historical evidence.

The owner samples the stdlib OS monotonic clock before its first injected-clock read and
checks all three time domains: logical UTC elapsed time, injected monotonic elapsed time,
and OS monotonic elapsed time. None may extend the original configured action budget.
This applies before permission work, after control/source I/O, after final market validation,
after receipt buffering, and after local/external evidence commits before success acknowledgment.
It requires no caller/watchdog scheduling to reject a late owner. Active-action watchdog
checks use the same OS age. Final acknowledgment rechecks current configuration/authority
without adding an event to an already completed risk action pair.

The watchdog also retains an OS timestamp for its last successful heartbeat. A missed gap
or a probe/lock wait that exceeds the configured budget fences the dispatcher before the
heartbeat can be renewed, even if both injected clocks freeze. Initial clock I/O is included
in the owner budget. Existing STOP, grant expiry, heartbeat/action bounds, risk/sizing,
pending reservations, quote validity, fee accounting and single-writer rules remain enforced.
No production interval or financial limit is selected; process fixtures use explicit test bounds.

A late completion may have already placed an order or booked an effect. Preserve committed
broker/settlement/feed/risk/account evidence. Refuse a success acknowledgment, fence future
new risk and let the owner attempt safety cancellation through usable accounting. Do not
turn an overdue acknowledgment into a zero-effect claim or fabricate a missing receipt.
Every post-commit DispatchBlocked preserves `outcome_may_exist=True`, including a fence,
expired authority or clock regression. Missing/incomplete account closure still refuses
full account qualification. Safety cancellation
confirmation and complete recoverable evidence remain separate outcomes.

## Durable physical-time evidence

Each v2 DISPATCH event adds canonical finite hexadecimal float samples:

- `sample_system_monotonic`: original owner action start, before injected-clock I/O.
- `checked_system_monotonic`: the permission check's initial physical sample.
- `completed_system_monotonic`: completion after permission and market validation.

Read-only risk reconstruction requires all three fields and verifies ordering, a constant
action start within each action, monotonic checks within/across actions, and strict elapsed
time below the signed action budget. Every ordinary UTC/injected-clock/window/schema check
remains in force. Rechained missing, boolean, nonfinite, noncanonical, expired, changed-start
or regressing system-clock evidence fails even when only a genesis risk minimum survives.
Receipts are local observations of configured code, not independent clock attestation.

## Independent synthetic process matrix

`tests/remediation/_paper_process_owner.py` creates one fresh paper owner from a locally
generated public-context bundle. The parent retains the TEST-ONLY operator signing key;
the child receives only the pinned public authority, signed scope and synthetic components.
The parent supervises only its own Popen child. All suspension/death operations target that
disposable child or the child's own PID. Bounded handshakes and cleanup reap every child.

The child freezes its two injected clocks, announces a precise boundary, and self-suspends
with SIGSTOP. The parent confirms kernel stopped state, independently measures elapsed
time, tests both account/ledger exclusion and verifies ledger/account bytes remain unchanged
while stopped. It then resumes the same owner, commits a signed STOP, or kills that child.

| Boundary exercised | Observed contract |
|---|---|
| Idle, beyond budget | OS heartbeat gap fences; frozen injected clocks cannot renew permission |
| Strategy or owner control probe | Resume after budget refuses new effects; a committed parent STOP is rechecked |
| External account INTENT after durable write | Resume cannot act using the old sample; incomplete evidence is retained |
| Broker PLACE INTENT after durable write | Resume refuses submission; open execution evidence prevents cancellation confirmation |
| Fill-cost calculation before booking | Resume refuses booking; no new cash/position/fee effect is created |
| Local risk EFFECT or external account EFFECT after commit | Existing order effects survive; late success is refused and incomplete closure cannot reopen |
| Idle pending/partially filled order with parent STOP | Only resumed owner confirms cancellation; fills/cash/fees remain conserved; closed histories inspect read-only |
| SIGKILL during idle partial fill, strategy, broker intent, fill cost, risk effect or account effect | Kernel locks release, but used claims/reopening remain blocked; complete lower accounting reconstructs, open broker intents refuse reconstruction |
| STOP writer behind a held control read lock | Attempted STOP is not reported committed; child termination releases the lock so STOP can commit, without manufacturing cancellation or complete account evidence |

The storage/control delays suspend at defined Python boundaries after a real local write or
before a control probe. They are not real disk exhaustion, blocked kernel fsync, machine
power loss, distributed filesystem behavior, broker integration or live market operation.
A supervisor cannot borrow the account/ledger lease to clean up a stopped owner. Killing a
process establishes death, not cancellation of known or uncertain execution effects.

## Evidence and remaining boundary

The full regression matrix and exact configured checks are in `remediation-progress.md`.
The combined account/risk/feed inspectors still grant no execution capability. Successful
historical inspection after STOP preserves every local/account byte. No production process
monitor, privilege separation, clock attestation, independent receipt-retention service,
account migration or automatic restart is added by these tests.

A deployment supervisor must run outside the owner failure domain and retain trustworthy
progress/denial evidence. The test parent can sign STOP with a temporary operator key; that
is not a production signing-key distribution policy. Real supervisor credentials/permissions,
clock and storage provisioning, operating capacity and provider/history qualification remain
open. Same-user Python can still alter modules or clocks; OS-clock checks are not OS isolation.
SIGSTOP on a running host does not qualify behavior across host sleep or reboot.

Next experiment: prototype an operator-bound, deny-only external supervision channel with
bounded heartbeat progress and durable stop receipts, without signing keys, execution access,
lease borrowing or automatic restart. Stop if replayed/stale progress clears a fence, a new
process can adopt a used account/session, or monitor death is represented as confirmed cleanup.
