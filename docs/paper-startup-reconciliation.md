# Paper startup reconciliation (ADR-46)

This opt-in read-only component binds configured artifacts to signed authority and evaluates
current controls against fresh broker, settlement and feed reconstruction. It creates no
execution lease and cannot reopen a used session. Phase 3 remains PARTIALLY COMPLETE.

## Configuration contract

`simulation.paper_startup.bind_paper_configuration` accepts actual strategy, RiskConfig,
SizingConfig, mapper, quality policy, supervisor silence bound, broker config and fill model.
It accepts no precomputed strategy/risk/sizing/data hashes. Strategies and mappers must expose
a nonempty JSON `configuration_payload()`. Tier1/Tier2 and UpstoxV3Mapper implement this
contract. Mapper fields include instrument bindings, timestamp/venue/provenance/entitlement
settings and clock interpretation bounds; evolving transport state and the callable clock
are excluded. No credentials are part of that descriptor.

Canonical typed JSON binds each role to `paper-startup-reconciliation-v1`, component type,
configuration and local source fingerprints. Risk also binds RiskEngine; data binds mapper,
quality engine, supervisor, pipeline and quote-to-tick source modules. Sizing config and its
algorithm share a source module. Derive the existing risk-rule version from actual risk
configuration and derive the feed mapper fingerprint from its artifact. Broker/fill settings
retain the existing durable broker configuration hash. Results contain immutable bytes;
`.hashes` returns a fresh mapping suitable for the existing signed AUTHORIZE contract.
This schema changes role hashes: old arbitrary declarations cannot be retroactively treated
as derived artifacts, and used histories cannot be migrated/adopted through this API.

Source reads require bounded regular local `.py` files, refuse final-component symlinks and
nonblocking FIFO/device reads, and compare device/inode/size/mtime before/after read and
against the path. Source capacity is 2 MiB; each configuration artifact is at most 128 KiB.
Missing, changing, nonfinite or oversized artifacts deny assessment. These are storage
bounds, not financial policy changes.

Descriptors and Python objects remain trusted contracts. A source fingerprint identifies
local module bytes; it does not attest loaded bytecode, transitive dependencies, monkey
patches, an untrusted descriptor, OS identity or filesystem isolation. Replacing source
requires a new signed binding even for a nonfunctional edit. Trusted roots, public keys,
external journal/control receipts and UTC clock provisioning remain necessary.

## Assessment contract

`assess_paper_startup` additionally requires the authority, exact session identity, original
sizing requests, all three externally retained minimum heads and a UTC clock. Steps:

1. Derive actual artifacts and check risk account scope against the session identity.
2. Hold the exclusive ledger recovery guard, then the shared control lock, matching execution
   lock order. Require exact signed role hashes and identity; verify current signature,
   broker hash, authorization window, STOP/revocation and anchored control history.
3. Replay fresh broker, lifecycle/portfolio and feed state under that same ledger guard.
   Keep all previous exact cross-history admission and consumed-liquidity checks.
4. Sample completion time, refuse regression, rederive configurations and recheck authority
   expiry while the original shared control lock remains held. A STOP writer waits for this
   bounded inspection; the returned result is only a point-in-time snapshot.
5. Require healthy quality and usable quote coverage. Derive fresh execution-eligible marks
   from replayed captured quote evidence for every held/pending instrument. Never substitute
   arbitrary caller prices or promote bars to execution quotes.
6. Reconstruct pending cash/shares and refuse active halts, instruments outside the current
   grant, original active order quantities above its cap, or gross/leverage/per-position
   exposure above actual signed risk configuration. Pending SELLs provide no proceeds or
   exposure credit. Existing cash reservation is before future fees; this assessment is no
   worst-price guarantee and does not replace the full fresh-order RiskContext.

A frozen `StartupReconciliation` returns reconciled/denial status, copied configuration
hashes, journal/control heads, pending BUY notional, evaluation times and an evidence hash.
`execution_reopen_allowed` is always false and cannot be set through the constructor.
The result grants no lease, writes no history, clears no halt and changes no ownership state.
Even a successful reconciliation retains `REOPEN_NOT_IMPLEMENTED`,
`FRESH_ORDER_RISK_CONTEXT_REQUIRED` and `OPERATIONAL_QUALIFICATION_OPEN` gates.

Denials distinguish changed configuration/identity/account, current authority rejection,
incomplete recovery, unhealthy/stale feed, active halts, current scope/risk limits and invalid
artifacts/inputs. Error details are not exposed. A later STOP invalidates current permission;
a cached successful result must never authorize an action.

## Acceptance evidence and next boundary

Forty synthetic startup tests cover matching actual artifacts; changed strategy/risk/sizing/
mapper/quality/silence; missing/corrupt/foreign recovery evidence; current STOP/revocation,
expiry during replay, clock regression, configuration mutation, rollback, active halts,
pending limits and narrower current grants. Probe both locks during replay. Verify no writes,
no ownership adoption and no execution capability. Two fresh inspector subprocesses produce
identical evidence; another fresh process rejects a subsequent STOP. Test every real mapper
constructor configuration axis and unsafe source artifacts. Existing SIGKILL recovery tests
remain in focused/full suites. These checks use temporary TEST-ONLY authority material and
synthetic data, not operational sessions or independent process attestation.

Next experiment: compose a fresh governed session from the same bound components and prove
per-action current-authority/configuration/risk/sizing checks through feed to settlement,
while used-session reopening remains blocked. Stop if a changed configuration/current STOP
permits new risk, replay replenishes liquidity, effects duplicate or incomplete evidence
produces an execution capability. Full used-session reopening policy, scheduling, stop-delivery
failure handling, coherent rollback, capacity/throughput and real runner qualification remain
open. Numeric/fee policies and historical evidence are unchanged.

## Follow-up — ADR-47

`fresh-paper-session.md` implements an opt-in fresh per-action strategy/risk/sizing/feed
composition under the existing sampled-clock contract. Its resulting durable histories
reconcile through this gate. This supersedes the earlier fresh-composition experiment for
that component only; used-session reopening stays blocked. The remaining-gate strings in
StartupReconciliation still apply to any proposed reuse of a recovered session.
