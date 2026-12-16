# Operator-bound first-start preflight and operating limits (ADR-55)

**Latest setup, 14 December:** SUNPHARMA/NSE and the concrete component values are
[owner selected](operator-paper-configuration-selection.json). Four actual empty
runtime roots are prepared. Follow the [operator setup](paper-operator-setup.md)
for the separate-account bootstrap and current source-clock blockers. Actual
public-key/account binding, independent heads and deployment qualification remain
open; selected JSON payloads are not a signed executable configuration.

**14 December update:** Private capture/retention/replay permission is
[owner-confirmed](private-data-use-confirmation.json), without independent document review.
The owner has selected the seven numeric paper limits in the
[updated operator packet](paper-first-session-rehearsal.md#concrete-operator-review-packet).
Concrete configuration/bindings and operating bounds remain incomplete; the planning
records grant no runtime authority. Qualified book/candle clocks, actual roots/retained
heads and bound preflight/rehearsal still block paper start. Earlier dated findings below
are historical; do not re-request the confirmed choices or infer execution permission.

**11 December update:** [First-session discovery and ORB rehearsal](paper-first-session-rehearsal.md)
locates current known recordings and proposed operator roots. Combined synthetic full-policy
supervision/operating/account checks pass. Actual source and approved operator provisioning
remain blocked; the dated preflight implementation contract below is unchanged.

Evidence date: 4 December 2026. Implementation baseline `749edd578f98a769a086ab1e832395432c4e80c7`
plus the current delta. The owner confirmed that Upstox intended-use permission and an
active-market capture are **both still pending**. No provider or real operator session is
connected by this work. Phase 3 remains **PARTIALLY COMPLETE**.

## What is implemented

`simulation.paper_preflight.assess_operator_preflight` inspects actual configured components,
current signed authority, an unused signed account mapping and fresh ledger under the existing
account -> ledger -> controls lock order. It never claims either ownership slot, initializes,
repairs or resets evidence. A busy account/ledger/control writer refuses promptly. Current
STOP/revocation/expiry, wrong retained minima, changed configuration, prior use, unsafe storage
or insufficient headroom refuses. Authorization and components are rechecked at completion.

The report has immutable `execution_allowed=False` and `operating_lane_qualified=False`.
`local_checks_passed` describes only the checks below, at observation time. The remaining
operator deployment/retention, provider permission and active-session capture gates stay
explicitly unverified. `write_preflight_report` exclusively creates/fsyncs the selected output
and its directory; an existing report is never overwritten. Reports are local observations,
not signing authority, independent attestation or reusable execution capabilities.

An opt-in `operating_policy` adds signed session duration, action count, cancellation latency,
journal/monitor reserves, minimum filesystem free space and four pinned root identities.
It requires the existing signed v3 monitor, account mapping and captured-feature composition.
The dispatcher validates actual policy, checks fresh evidence again before ownership claims,
and applies the budget on its original owner. Omitting/changing the runtime budget cannot
reuse the signed configuration. Direct fresh composition requires the actual bound clock
capability. Legacy policy paths remain explicit and do not qualify this operating envelope.

## Prepare the concrete operator inputs

Use [the incomplete planning worksheet](operator-paper-session-inputs.example.json) to record
actual choices. It is a worksheet, not an executable configuration file or another approval
flow. Null values are unknown and are never interpreted as defaults. The required instrument,
virtual capital, risk, sizing, quantity, expiry, duration and operational bounds are not chosen
by this implementation. Do not copy synthetic test limits into an operating session by default.

1. Establish the actual runtime user, host, canonical controls/account/ledger/monitor roots,
   public verification key and independently retained control/account minima. Review permissions,
   ACLs, signing-key custody and receipt retention. The four roots must be separate, owned by
   the runtime UID and not writable by group/other users. Pins include path/device/inode/UID;
   runtime refuses a changed root. Keep the private signing key outside runtime.
2. Construct the concrete strategy/risk/sizing/mapper/quality/features/account components and
   the existing supervision policy. Supply every operating bound explicitly, then derive the
   actual configuration hashes. Obtain operator-signed AUTHORIZE and the account/root/session
   mapping outside runtime. Provision the fresh marker, empty execution journal and unused
   account mapping using the existing explicit APIs; never reuse an earlier slot.
3. Run the read-only preflight below and retain its report independently. A pass leaves the
   account/ledger unused. Launch the monitor using its exclusive START binding, then construct
   the dispatcher with the same components and operating policy. Monitor launch remains the
   authoritative one-use channel/receipt check; preflight does not reserve a monitor channel.
   Runtime repeats freshness/authority/headroom checks and does not consume a fresh account
   later if the caller's bootstrap wait has already failed.
4. Exercise STOP, close and fresh-process read-only reconstruction on the proposed host and
   approved bounds. Record operator-request-to-commit/fence/cancellation timing externally;
   verify exact cash/fills/fees and original journal bytes. Keep used-session reopening blocked.
   Check `cancellation_confirmed`, `cancellation_within_budget`, errors and complete receipts;
   `close()` returning true means the owner joined, not that the session was qualified.

Core API sketch (values/components are supplied from the established operator inputs):

```python
from simulation.paper_operating_limits import operating_policy
from simulation.paper_dispatcher import dispatcher_policy, PaperDispatcher
from simulation.paper_preflight import assess_operator_preflight, write_preflight_report

limits = operating_policy(
    roots,  # exact keys: ledger, controls, account, monitor; canonical existing Paths
    max_duration=approved_duration,
    max_actions=approved_action_count,
    max_stop_latency=approved_fence_to_cancel_bound,
    reserve_records=approved_record_and_monitor_reserve,
    reserve_bytes=approved_history_byte_reserve,
    min_free_bytes=approved_filesystem_reserve,
)
policy = dispatcher_policy(
    approved_action_timeout,
    approved_heartbeat_interval,
    supervision_policy=supervised_policy,
    operating_policy=limits,
)
components = {**actual_components, "dispatch_policy": policy}
# Derive hashes, sign/provision the unused roots and retain minima outside runtime first.
result = assess_operator_preflight(
    ledger_root,
    identity,
    config,
    cost_model,
    authority=authority,
    account_minimum_head=retained_account_minimum,
    clock=trusted_utc_clock,
    **components,
)
write_preflight_report(result, new_report_path)
# A passing report is advisory. After other operating gates and exclusive monitor launch:
# PaperDispatcher(..., supervision=monitor.channel, operating_policy=limits, **components)
```

This API intentionally accepts no private key, provider token or permission-grant writer.
No CLI loads/imports arbitrary Python component names from the planning worksheet.

## Budget and storage semantics

The OS-monotonic duration starts at budget construction before the writer's preflight and
bootstrap. The original owner and watchdog both enforce it, including frozen injected clocks
and time spent on permission I/O. Reaching the duration fences new risk and schedules owner
safety cancellation. `max_actions` counts started process/assess/decision/quote dispatches,
including no-trade decisions and duplicate quotes. It is not an order count. Admission beyond
the bound refuses before another financial/risk action intent. Safety cancellation, necessary
TTL maintenance and inspection do not consume or reset that count; all normal safety gates
and original journal caps remain in force.

`max_stop_latency` measures the interval from the dispatcher's **first local fence** to
confirmed cancellation. It cannot observe when an external operator requested STOP or when
a waiting writer committed it. Status reports both confirmation and within-budget result;
late confirmation stays visible with `STOP_LATENCY_EXCEEDED` and within-budget false. It is
not a hard real-time/preemption guarantee for a blocked filesystem or a stopped process.
The independent deny-only monitor still cannot cancel or claim that cleanup succeeded.

At startup and before/after admitted actions, inspect broker, settlement, feed, risk, account
and control byte/record headroom against existing caps. Retain at least the declared reserve;
controls also retain their existing STOP byte reserve. Check remaining monitor exchanges and
filesystem `f_bavail * f_frsize` for every root. No reserve or monitor quota is automatically
increased, rolled over, reset or pruned. Source/header/schema and current ownership checks
remain the underlying journals' responsibility; headroom measurements alone validate no chain.

A single action may grow several histories, and concurrent disk use may consume free space.
These are measured reserves, not an allocation or per-action growth forecast. A post-commit
headroom/deadline loss retains actual effects and `outcome_may_exist=True`; evidence is marked
incomplete. Safety cancellation can proceed only through usable lower accounting. No late
cleanup completes missing evidence or permits a used account to run again.

New risk DISPATCH receipts retain one canonical OS budget-start sample and a contiguous action
index. Read-only reconstruction checks exact shape/types, a constant start across actions,
action count and elapsed duration within the signed bound. These remain trusted-clock
observations. Loaded bytecode, transitive dependencies, ACLs, OS isolation, external retention,
provider use rights and coherent rollback are not established by local hashes or mode bits.
The extracted clock source is also signed; new code requires newly bound grants/artifacts.
Historical artifacts and their matching readers are preserved, never silently upgraded.

## Evidence and next experiment

The [dated synthetic rehearsal](qualification/2026-12-04-operator-preflight/README.md) exercises
preflight without mutation, first-start, partial fill, duplicate conservation, STOP, closure and
fresh-process read-only account inspection. It does not provide a real operator setup. Exact
configured checks and counts are in [remediation progress](remediation-progress.md).

The smallest next experiment is to complete the actual operator worksheet and local host
provisioning, then repeat this bounded first-start/STOP/read-only inspection on that host.
Before connecting Upstox, resolve its intended-use permission and qualify an active-market
capture through the actual observation mapper. The owner confirmed both are pending; this
batch does not infer permission or send a request. Existing draft wording is in the
[provider decision record](provider-qualification/provider-decision.md).

Stop on missing/unsafe evidence, cap/headroom breach, duration/action exhaustion, invalid
required feed data, unknown state, duplicate financial effects, financial mismatch, or
cancellation that is unconfirmed/over budget. Preserve evidence and inspect read-only; never
reopen a used account to clear a failure. No operating lane, strategy profitability or paid
signal service is qualified here.
