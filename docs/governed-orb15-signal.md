# Governed captured ORB-15 signal — ADR-64, 10 December 2026

**Later increment:** [ADR-65 governed ORB-15 execution](governed-orb15-execution.md)
adds an explicit full-policy mode with entry caps and stop/target exits. The dated contract
below describes its original scope; the default signal-only mode is retained.

This increment binds the existing ORB-15 screen to captured features and candidate production
inside the governed internal-paper session. It is synthetic signal-component qualification.
The contract is explicitly `captured-orb15-signal-only-v1`. The offline research contract's
actual-entry scenario caps, stop and target execution are **not** provided by this adapter.
Complete and qualify those before an actual ORB paper session. No strategy promotion,
provider attestation, operating readiness or economic result follows from these tests.

## Explicit composition

Construct `simulation.paper_orb15.CapturedOrb15Policy` with an explicit `Orb15Spec`,
`session_open`, `venue`, `max_observations` (16–256) and `max_signal_delay` (positive, less
than one minute). No numeric operator or market-hour default is added. Instantiate
`CapturedOrb15Strategy(policy)` as the bound strategy and pass the policy as `feature_policy`
to the existing `PaperDispatcher`. Bind and sign the actual components before constructing
it; the existing `dispatcher_policy` must include the same intraday opening, and the final
signal deadline must precede entry cutoff. The plan capital must equal the configured
initial cash. INTRADAY costs and the concrete standard India cost implementation with the
same **schedule contents**, not merely its name, are required. New implementation sources
require new bound operator artifacts; old grants and journals are not migrated.

The adapter has only an instrument, feature-policy hash and strategy version. It receives
immutable `FeatureSnapshot`s; it owns no feed, mutable source ledger, broker, risk, account
or authority handle. Source/model/feature implementations and the selected fee content are
pinned by the policy and existing signed component hashes. The ordinary intelligence to
risk to sizing to durable paper broker sequence remains authoritative. A source hash is
not host isolation or protection against hostile Python code.

## Canonical finalized bars and frozen availability

`data.live.finalized_bar.FinalizedMinuteBar` extends canonical `LiveObservation`. Callers
must explicitly declare `interval_seconds=60`, `timestamp_semantics="BAR_START"`,
`finalized=True`, `adjusted=False`, a minute-aligned event time, a publication time at/after
that minute's close, receipt at/after publication, ingestion at/after receipt, and a nonempty
capture reference. The existing journal encodes and allowlists this exact subtype; base
observation serialization is unchanged. Constructor metadata is a source declaration,
not evidence that a provider actually implements these semantics.

Feed the subtype through the existing `dispatch("assess", observation)` path. The policy
uses the existing journal's completed, quality-accepted ASSESS pairs. PROCESS quote frames
continue to provide independent execution books; their OHLC fields never become bars.
The provider mapper does not create finalized bars automatically, and ordinary mapper
quotes are insufficient. A qualified bar adapter/collector remains an activation dependency.

Each candidate minute must match the pinned instrument/provider/venue, India-equity lane,
INR and REGULAR session. The effective availability is the maximum of publication, receipt,
ingestion and **journaled local processing** time. A backdated source timestamp cannot make
a later local submission available at an earlier minute deadline. Future evidence and an
unresolved feed intent fail. Accepted distinct revisions consume the explicit bounded
capacity; histories are not pruned. Rejected observations do not supply required minutes.
Bars after the signal window supply no signal inputs. The exact permitted universe contains
only the pinned instrument.

Reuse `research.intraday_screen.screen_session` and its original plan validation. Resolve
each required minute at its own close plus declared delivery lag, select the highest visible
revision, and freeze the consumed prefix. Missing/late minutes, off-tick prices and zero
volume block the decision. Revisions known by the minute deadline can change the range;
later revisions cannot repair a missed minute or rewrite the range. A pre-deadline cycle
is attributable AWAITING_DATA; completed no-breakout and reference-price UNAFFORDABLE outcomes
remain no-trade. Record the original screen, selected observations, prefix hash, availability
provenance and exact snapshots in the existing decision trace.

A first decision later than the declared signal-age bound records the original signal but
emits no BUY. Before that bound, a signal produces a deterministic allocation hint; no
screen scenario quantity becomes an order. The hint passes normal operator risk, signed
quantity caps, sizing, pending reservations and actual later-book execution. A submitted
BUY in the lifecycle suppresses every later entry attempt, including after cancellation or
exit. Risk rejection without submission does not claim an entry. The entry cutoff and daily
liquidation override remain those of ADR-63, and STOP/risk vetoes still deny exits.

## Verification, limits and the next experiment

Existing read-only reconstruction rebuilds typed inputs, frozen features, candidate
suppression, risk and sizing from the actual captured prefix. It rejects a false feature
claim even after local risk-journal rechaining when inspection starts from a retained
genesis minimum. A fresh Python process reproduces the evidence hash without changing
ledger files. Independently retained minima remain necessary; recovery never permits
reopening. `feature_provenance_qualified` describes deterministic journal reconstruction,
not actual source/time/calendar rights or operational qualification.

See [dated evidence](qualification/2026-12-10-governed-orb15/README.md) and
[progress](remediation-progress.md). The next bounded experiment must move the offline
fee-inclusive scenario sizing and actual-entry range-low bracket semantics into this
governed broker: an adverse partial entry, non-increasing share ceiling, stop trigger and
strictly later-book exit, retaining quantity caps, STOP and risk vetoes. Missing or partial
exits must remain nonflat. Do not imply those properties from this signal adapter.

Actual permitted finalized bars, independent book/clock/session qualification, instrument/
tick metadata, approved financial/operating settings, operator provisioning/retention,
intended-host rehearsal and economic evidence remain open. Stop on missing/late/ambiguous
bars, stale signals, unknown authority/source/session/time, any risk/budget/storage refusal,
uncertain accounting or missed flat deadline. Preserve journals and actual positions; never
invent fills, alter financial policy to make a test trade, or reopen a used ledger.
