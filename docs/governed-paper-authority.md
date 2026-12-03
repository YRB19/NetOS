# Signed authority for private internal-paper execution

Implemented 1 December 2026 against starting HEAD `3340be0`. This is the first
Phase 3 component (F01/F16), not a complete governed session or an operational lane.
The raw bar and tick adapters remain research/simulation components. Only the explicit
`GovernedPaperBroker` path described here applies these operator checks.
The current v2 boundary also requires exclusive session ownership and a recovery preflight
marker; see [paper-session ownership](paper-session-ownership.md) (ADR-41).

## What the boundary enforces

`governance/config/paper_authority.py` verifies operator commands using a supplied,
pinned RSA public key, SHA256 and PKCS#1 signatures through local OpenSSL. There is
no default operator/key, private-key access, signer, provider call or ambient clock.
The runtime receives signed commands; signing belongs outside its trust boundary.

Commands have schema `paper-operator-command-v1`, an operator identity, monotonically
increasing sequence, previous signed-envelope hash, aware issue time, action and payload.
Sign the exact UTF-8 output of `canonical_bytes(body)`; the envelope contains `body`
and a strict base64 `signature`. The complete envelope supplies the next SHA256 head.
Duplicate JSON fields, unknown schemas/actions, invalid signatures, changed payloads,
reordered/missing commands and backwards command times fail verification.

`OperatorControlStore.initialize()` explicitly creates an empty, stopped store. Readers
never initialize or repair it, and initialization refuses an existing history.
`append()` accepts only a verified, correctly chained, already signed command. It writes
the complete history with the shared atomic JSON replacement helper (file fsync and
best-effort directory fsync), under an exclusive POSIX advisory lock.

Supported actions:

| Action | Effect |
|---|---|
| `AUTHORIZE` | Activate one new, uniquely identified grant. Reused grant IDs fail, including after a stop or revocation. |
| `STOP` | Clear the active grant. Existing authorization cannot resume it. |
| `REVOKE` | Permanently disallow the named authorization; clear it when active. |

A grant requires an authorization ID, session ID, `INTERNAL_PAPER` mode, `INR`, an
explicit instrument list, strategy/risk/sizing/data/broker SHA256 hashes, validity start,
exclusive expiry and a positive whole-number maximum order quantity. No numeric order
limit or operational trading choice is supplied by default. The broker hash binds the
actual account label, initial paper funds, execution assumptions/policies, trade type,
adapter identity and actual cost schedule contents, not just a schedule version label.

The bounded history allows 256 commands and 1 MiB. A final command slot and 8 KiB of
byte capacity are reserved so authorizations cannot fill the store while it remains active.
At capacity it fails closed; there is no automatic pruning or new empty history.

## Runtime use and evidence

Construct `PaperSessionAuthority` with the pinned store, exact authorization/session IDs,
expected strategy/risk/sizing/data hashes and an operator-retained `ControlHead` receipt.
Construct `GovernedPaperBroker` with that authority, its real paper config/cost model,
an injected processing clock and an acquired matching `PaperSessionLease` from an explicit
operator-owned ledger root. A missing lease grants no execution permission. `preflight()`
checks both authority and ownership evidence; it does not cache
permission. `authenticate()` remains only the inherited offline API-session descriptor,
not startup authority or an operator identity.

Every `place_order`, including an exact retry, and every `on_tick` re-reads and verifies
current controls. The active grant, IDs, time window and all config hashes must match.
Placement also checks signed instrument and quantity scope. Validity is
`valid_from <= now < expires_at`. Supplied tick/heartbeat processing time must agree with
the injected session clock; a backwards clock cannot authorize execution.

A shared control-file lock spans the permission check and broker action. A signed STOP
append takes an exclusive lock, so it cannot commit between that check and action.
The lock orders events at this local boundary; it does not guarantee instantaneous
delivery of a stop that has not yet acquired the lock and committed.

On an observed stop, revocation, expiry or invalid control evidence, the next trusted-time
placement/tick/heartbeat cancels all active remainders without changing booked fills,
fees, cash or positions. Existing TTL expiry may already have made an order terminal.
There is no background heartbeat scheduler. Queries, broker lookup, cancellation and
settlement/reconciliation remain available. Original fill reports still apply once through
the existing lifecycle and portfolio. An authorization refusal before submission is a
typed `AuthorizationDenied` (`BrokerRequestError`); an I/O error after acceptance retains
the lifecycle's uncertain-outcome semantics and must not be treated as proof of no order.

`authorization_evidence()` returns immutable order/fill admission records with the exact
control sequence/hash, grant/session IDs, operator key fingerprint, processing time and
actual broker configuration hash. Exact retries do not multiply effect records. The
assumptions payload identifies `signed-private-paper-session-v2`, the mandatory ownership
policy and configured authority/restart head. Parent fill reports retain their underlying execution-model
version. The extra admission evidence identifies the governed composition; it is not
persisted atomically with broker state in this component.

## Recovery and trust limits

The current head returned by an operator append must be retained outside a history an
untrusted process could roll back. The reader also remembers every head it has observed.
Restart with a required STOP head blocks even if the history was truncated before that
stop. A fresh process supplied an old head and a coherently rolled-back history cannot
discover the missing tail independently. Do not obtain a supposedly independent restart
anchor solely by rereading that same mutable history. Head distribution/checkpointing and
the operator's trusted clock/key provisioning are still deployment prerequisites.

The signature authenticates the configured key's command, not a human login, independent
publication time or operating-system privilege. The current import rules continue to deny
research/intelligence governance access, but arbitrary code with access to the private key,
control directory or raw broker can bypass Python-level composition. Private keys must
remain outside the runtime; process/filesystem isolation has not been qualified here.
The non-broker configuration hashes are supplied by composition, not automatically derived
from a complete strategy/risk/feed runner. The quantity cap supplements existing risk;
it is not a substitute for portfolio, pending-order, cash or notional limits.

A failed STOP write raises and is never acknowledged as a committed stop. The previously
committed grant remains on disk. Delivery/failure handling at an operator endpoint and a
reliable out-of-band stop remain open; a synthetic disk-full test does not qualify them.
Likewise, full history verification has a bounded storage size but no measured production
latency guarantee. Directory fsync support depends on the filesystem.

Control writer locks remain separate from the mandatory exclusive trading-session lease
added by ADR-41. That lease excludes other owners of the configured canonical ledger root
and blocks empty-ledger restart after possible state changes. Broker orders, consumed quotes,
fees, financial state and admission evidence still require durable restoration; the marker
does not provide it. A fresh-process STOP test proves only the control boundary. Durable
intent/effect journals, reconciliation before restart, complete feed-to-settlement composition,
global account/root mapping and bounded broker/feed state remain open. No real key, session authorization or trading permission was
installed by the implementation tests, which use temporary synthetic operator keys.

## Durable component update — 2 December 2026 (ADR-42)

The opt-in `DurablePaperBroker` now records fsynced intent/effect pairs under a different
signed config identity. Offline inspection reconstructs broker state and admission receipts
without reopening the session. This in-memory governed component remains unchanged in scope;
full lifecycle/portfolio/feed recovery and current-permission reconciliation remain open.
See `paper-execution-journal.md` for the new component and its trust/failure limits.

## Joint accounting recovery update — 2 December 2026 (ADR-43)

A settlement coordinator and read-only inspector now reconstruct lifecycle/approval and
portfolio state against durable broker evidence. The leaf consumes a previously authorized
broker and cannot write operator controls. Preserved approvals and historical receipts are
not current permission. Feed/pending-risk recovery, actual config derivation and the current
permission gate before reopening remain open. See `paper-settlement-recovery.md`.
