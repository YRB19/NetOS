# Paper-session ownership and recovery preflight

Update, 2 December 2026 (ADR-42): an opt-in durable broker now journals actions and
supports read-only broker reconstruction. See `paper-execution-journal.md`. Inspection
does not reset this marker or grant session reopening; joint recovery remains open.

Implemented 1 December 2026 against starting HEAD `3340be0` (ADR-41). This adds
exclusive ownership and a conservative restart gate to the signed authority boundary.
It does not implement broker/portfolio/feed restoration or qualify an operational session.

## Acquisition and scope

`PaperSessionLease` in `governance/config/paper_session.py` takes an operator-configured
canonical paper-ledger directory and an explicit `PaperSessionIdentity`. The identity
binds account label, INR, session ID and actual broker/strategy/risk/sizing/data/key context.
Use `GovernedPaperBroker.session_identity(config, model, authority)` to derive it.

Initialization is explicit and refuses existing evidence. Acquisition never creates or
repairs missing storage. It takes a nonblocking exclusive POSIX lock for the entire owner
lifetime. A second instance/process using the same canonical directory is refused,
including through a directory symlink alias. No PID-liveness guess breaks an existing lock.

One acquired lease binds one broker object and its original process and execution thread.
Forked children cannot use the inherited capability; closing a child's duplicate cannot
unlock the parent. Other threads cannot execute or close the owner's lease. Schedule
heartbeat work on the owning execution thread, rather than invoking the broker directly
from a timer thread. Query/settlement orchestration still needs a complete runner.

`GovernedPaperBroker` now uses `signed-private-paper-session-v2`, with
`exclusive-paper-session-v1` in the configuration/assumptions identity. Supply an acquired
matching lease along with signed authority and clock. A missing lease grants no preflight,
placement or tick permission. Old v1 grants do not silently authorize the changed model.

## Durable state machine

| Phase | Meaning | Fresh acquisition |
|---|---|---|
| `FRESH` | Explicit initialization, or orderly close without any admitted broker mutation | Allowed with exact identity |
| `OPEN` | Owner acquisition acknowledged; a crash makes subsequent execution state uncertain | Refused: recovery required |
| `DIRTY` | A broker mutation was admitted before the broker could act | Refused: recovery required |
| `RECOVERY_REQUIRED` | An owner closed after possible state changes | Refused: recovery required |

The bounded, checksummed ownership marker is **not** a broker checkpoint or event journal.
Before placement/retry, quote consumption, heartbeat/time advancement or cancellation, the
lease verifies its process/thread, binding, held lock/root inode and exact observed marker.
It commits `DIRTY` before the first such call, even if that call later rejects, produces
no fill or fails. This preserves uncertainty instead of treating absence of booked fills
as proof that nothing happened. It also covers consumed quote identities and order clocks.

Marker replacement uses the shared atomic writer, followed by a mandatory directory fsync.
An unacknowledged write/sync poisons the owner before action; restoring the file or storage
does not revive that capability. Marker revision/content rollback, replaced root/lock,
missing/corrupt/oversized/nonregular state and symlinked marker files block action. Reads
are bounded to 16 KiB and nonblocking for nonregular files.

Orderly close after a mutation records `RECOVERY_REQUIRED` and releases the descriptor.
Process death releases the kernel lock but leaves `OPEN`/`DIRTY` evidence, so a newly empty
broker cannot continue. An unused owner may close back to `FRESH`. A close/write failure
raises and still releases ownership without erasing the previous uncertain marker. The
lock file is retained, not unlinked on release. There is no reset/mark-recovered API.

Signed stop/revocation still blocks new risk. The current owner can cancel resting
remainders; original reports remain readable after release and can be settled once by
the existing lifecycle/portfolio. A former owner cannot submit, consume quotes, advance
the broker clock or cancel after releasing its lease. A new signed authorization cannot
erase a recovery requirement in the same ledger.

## Account binding update — 3 December 2026 (ADR-51)

The opt-in dispatcher now supports a signed account/root policy and separate operator
registry, holding account ownership before this ledger lock. Retained external receipts
cover all four local histories and prevent a second ledger/writer within that pinned
namespace. Used claims and incomplete evidence cannot reopen. See `paper-account-binding.md`.
The direct lease and legacy policy-free paths retain the narrower one-directory contract
below; trusted namespace/account provisioning and coherent rollback remain open.

## What remains open (original one-directory ownership contract)

This lock protects one configured ledger root, not every directory with the same label or
grant. The deployment must supply one trusted canonical root per paper account. Choosing
another directory creates a separate ledger; no global account/root registry enforces that
mapping yet. Authority unit tests explicitly use separate synthetic ledger roots when they
exercise multiple independent brokers. Ownership acceptance tests share one root.

Checksums detect accidental/in-process-observed changes; they do not authenticate runtime
ownership evidence against an actor who can coherently rewrite the filesystem. Trusted
root/key/config provisioning, permissions and OS isolation remain necessary. Arbitrary
Python code can bypass composition via raw research adapters. This is local POSIX behavior;
network/distributed filesystem locking, real power-loss durability, platform portability
and unattended operation have not been qualified.

The restart gate currently refuses all potentially used session state. Durable order,
accepted-time, fee, fill, consumed-quote, lifecycle, portfolio and admission journals must
be implemented and reconciled before a recovery path can safely reopen it. A valid grant,
an unlocked PID, clean balances, orderly shutdown or a new grant is not a recovery verdict.
The fresh-process crash tests demonstrate refusal, not restored execution or replay safety.
Independent scheduling, complete feed-to-settlement composition, bounded broker/feed state
and stop-delivery failure handling also remain open.

## Joint accounting update — 2 December 2026 (ADR-43)

An opt-in combined checkpoint and inspector now rebuild lifecycle/approval and portfolio
state against the reconstructed broker. Accounting success does not reset this marker,
clear a halt or acquire an execution lease. See `paper-settlement-recovery.md`.
