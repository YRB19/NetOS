# Operator account-to-ledger binding and retained receipts (ADR-51)

The opt-in account policy closes the local account-label/reset gap in the governed paper
dispatcher. One operator-provisioned registry slot binds an INR paper account to one canonical
ledger directory, its device/inode, and the exact session/configuration identity. A separate
account lock is held before acquiring ledger ownership. Used accounts cannot reopen, switch
sessions, rotate directories or acquire a second writer through this path.

This is synthetic/offline infrastructure. No real account or key was provisioned. Phase 3
remains PARTIALLY COMPLETE; no operating lane or paid service is qualified.

## Provisioning contract

1. Configure `AccountLedgerPolicy(registry_root, ledger_root, account_id, operator_id,
   public_key)` from the operator boundary. Registry and ledger trees must be disjoint.
   Use one trusted registry namespace for all sessions of an account. Account slots are
   derived only from account/currency, so another key, operator, session or directory cannot
   create a second slot within that namespace.
2. Supply `account_policy=policy` when calling `bind_paper_configuration`. Its canonical
   paths, account/operator identities, public-key digest and whole-module implementation
   fingerprint become part of the signed data artifact. Derive the normal exact identity
   from the actual configured broker and signed authority. Removing/changing this policy
   cannot reuse that authorization.
3. Explicitly initialize the unused ledger ownership marker and execution journal. Create
   `AccountLedgerStore(policy, identity)` and obtain `binding_payload()`. The operator signs
   its canonical bytes using the existing RSA/SHA-256 envelope convention. Provision with
   `store.initialize({"body": payload, "signature": base64_signature})`. Runtime validates
   the signed envelope using only the pinned public key; there is no signing API or private
   key in this component. Initialization refuses any existing account evidence.
4. Retain the returned immutable `AccountHead(sequence, digest)` outside rollbackable runtime
   storage. Supply it as `account_minimum_head` to `PaperDispatcher` together with the signed
   `account_policy`. The authority's operator ID/key must match. Subsequent heads are exposed
   by `snapshot()` and `status()`, including the final head after `close()`. The operator must
   retain updated receipts independently; reading the current file to invent a restart
   minimum defeats rollback detection.

There is no automatic default account registry, real provisioning command, account migration,
rotation, binding replacement or used-session reopening. If bootstrap fails after claiming the
account, preserve that claim for inspection. A missing marker, empty portfolio, new grant or
new directory does not reset it. Legacy sessions without this policy still run under their
prior contract and report `account_binding_qualified=False`. Do not label those paths globally
account-isolated. Direct `FreshPaperSession` with this policy also requires the corresponding
live account capability; omitting the dispatcher capability is refused before composition.

## Durable action receipts

The registry stores a signed immutable mapping plus a bounded hash chain:

| Record | Meaning |
|---|---|
| `START` | Account claimed before acquiring the ledger lease; irreversible through public APIs |
| `BOOTSTRAP` | Exact initial broker, settlement, feed and risk-journal heads |
| `INTENT` | Action name and exact four-head prefix, before the local risk intent and any action effects |
| `EFFECT` | Matching intent digest and four heads after the complete local risk effect, before success acknowledgment |
| `CLOSE` | Exact final heads after owner safety reconciliation and successful ledger close |

Each action advances the risk head by exactly two records. Prefixes are continuous, all four
heads are exact typed values, and local broker/feed/risk pairs must be complete. Settlement
uses its existing event/checkpoint sequence, which can be odd. No-op heartbeat polls conserve
account and local journals. Physical permission checks also revalidate the account capability.
The watchdog retains its read-only role and never borrows the owner's account or ledger lease.

Missing/corrupt/duplicate-field/nonregular/symlinked evidence, signature/configuration mismatch,
file rollback, replaced registry/ledger/lock storage, or an absent external minimum refuse new
risk. Failures poison the current capability. The owner may still attempt known-order safety
cancellation through usable lower accounting. An external write failure after a local effect
leaves an unresolved account intent, not proof of zero effects. Safety cleanup cannot repair
or complete that account evidence. `cancellation_confirmed` and account completeness are
separate diagnostics. `close()` confirms the writer exited; inspect its account qualification
and receipt to distinguish successful shutdown evidence from a failed final receipt.

Use nonblocking exclusive POSIX account locks for the owner lifetime, bound to the original
process/thread and lock/root inodes. File replacement flushes/fsyncs content and requires a
directory fsync before acknowledgment. Bound the external file to 2 MiB, 1,024 records and
16 KiB/record, measured with the writer's actual JSON encoding. Reserve intent, effect and
close capacity before an action. Exhaustion refuses new risk without pruning or rotation.

## Read-only reconstruction

`inspect_account_session(root, identity, config, model, authority=..., account_policy=...,
account_minimum_head=..., requests=..., **components)` takes the account lock and verifies
the signed mapping, complete chain and retained account minimum. It requires a completed
`CLOSE`; open bootstrap/action evidence remains explicitly incomplete. Retain the original
request bindings just as for `inspect_risk_memory`.

Derive four local minima from the final account receipt and independently reconstruct actual
broker, settlement, feed, observed risk and configured decision provenance. Verify every
external head is an exact local prefix, each action matches its original risk intent, every
local action is covered in order, and final histories have no uncovered suffix. The risk
inspector holds the ledger/control guards during reconstruction. A subsequent ledger guard
re-reads all histories and compares exact final heads and prefixes before returning; changes
across that interval fail. The account lock spans both checks. Results contain immutable
account-head and risk evidence plus an evidence digest and always
`execution_reopen_allowed=False`. Inspection writes no ledger or account bytes and permits
historical reconstruction after current STOP/revocation/expiry.

A process killed after local decision effects but before the account effect leaves complete
local risk evidence with an unresolved external account intent. Fresh account acquisition and
complete account inspection both refuse it. Reconstructing lower accounting separately does
not grant execution or make the account chain complete.

## Trust and next experiment

The registry is external to the ledger directory; that is not independent timestamping,
remote attestation or OS permission enforcement. Operator keys, registry namespace, paths,
filesystem ownership, physical clocks and receipt retention remain trusted provisioning.
An actor able to rewrite every trusted root and every retained receipt coherently can still
roll back the system. A separately signed registry/root or new account label is an explicit
operator configuration decision, not automatic continuity with the old account. Local POSIX
locks and fsync tests do not qualify a distributed filesystem or real power-loss behavior.
Raw research adapters and arbitrary same-user Python code remain outside this boundary.

Next experiment: exercise an independent process supervisor with synthetic owner SIGSTOP,
SIGKILL and delayed storage/control operations. Preserve account/ledger locks and uncertainty;
resume must recheck STOP/deadlines before new effects, and only a valid owner can confirm
cancellation. Stop if supervision admits a second writer, manufactures completed cancellation,
changes durable history, or turns incomplete evidence into an execution permit. Choose no
production time/risk limits or real-session operation from these tests.
