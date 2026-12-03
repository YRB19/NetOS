"""Durable paper actions and read-only reconstruction after process loss."""

from decimal import Decimal

import pytest

from governance.config.paper_session import PaperSessionLease, SessionRecoveryRequired
from risk_execution.broker.adapters.durable_paper import DurablePaperBroker, inspect_paper_recovery
from risk_execution.broker.paper_journal import PaperExecutionJournal
from tests.remediation.test_paper_authority import Rig
from tests.remediation.test_paper_authority import operator_key as operator_key
from tests.slice13c.test_internal_paper_broker import at, lv, req, tick


class JournalRig(Rig):
    def __init__(self, root, key):
        super().__init__(root, key)
        self.scope["configuration_hashes"]["broker"] = DurablePaperBroker.configuration_hash(
            self.config, self.model()
        )
        self.ledger = root.parent / "durable-ledger"

    def broker(self):
        authority = self.authority()
        identity = DurablePaperBroker.session_identity(self.config, self.model(), authority)
        if not self.ledger.exists():
            PaperSessionLease.initialize(self.ledger, identity)
            PaperExecutionJournal.initialize(self.ledger, identity)
        lease = PaperSessionLease.acquire(self.ledger, identity)
        self.leases.append(lease)
        paper = DurablePaperBroker(
            self.config, self.model(), authority=authority, clock=lambda: self.now, lease=lease
        )
        return paper, paper.authenticate()

    def inspect(self, head):
        return inspect_paper_recovery(
            self.ledger,
            DurablePaperBroker.session_identity(self.config, self.model(), self.authority()),
            self.config,
            self.model(),
            minimum_head=head,
        )


@pytest.fixture
def rig(tmp_path, operator_key):
    value = JournalRig(tmp_path / "controls", operator_key)
    value.append("AUTHORIZE", value.scope)
    yield value
    value.close()


def test_partial_fill_reconstructs_cash_order_fees_quotes_and_admission(rig):
    paper, session = rig.broker()
    paper.place_order(session, req("partial"))
    rig.now = at(1)
    reports = paper.on_tick(tick(1, [lv(4, 100, 4, 100)]), now=rig.now)
    head = paper.journal_head
    expected = paper.ledger_snapshot()
    expected_state = paper.recovery_state_hash()
    rig.leases[-1].close()
    recovered = rig.inspect(head)
    assert recovered.ledger_snapshot() == expected
    assert recovered.get_fills() == reports
    assert recovered.state_hash == expected_state
    assert recovered.authorization_evidence() == paper.authorization_evidence()
    assert recovered.verify_ledger() == []
    assert recovered.ledger_snapshot()["positions"] == {"RELIANCE": 4}
    with pytest.raises(SessionRecoveryRequired):
        PaperSessionLease.acquire(rig.ledger, recovered.identity)


def test_multiple_fills_and_replayed_quote_reconstruct_without_duplicate_effect(rig):
    paper, session = rig.broker()
    paper.place_order(session, req("two-fills"))
    quote = tick(1, [lv(4, 100, 4, 100)])
    rig.now = at(1)
    paper.on_tick(quote, now=rig.now)
    assert paper.on_tick(quote, now=rig.now) == ()
    rig.now = at(2)
    paper.on_tick(tick(2, [lv(6, 100, 6, 100)]), now=rig.now)
    head = paper.journal_head
    expected = paper.get_fills(session)
    rig.leases[-1].close()
    recovered = rig.inspect(head)
    assert recovered.get_fills() == expected
    assert len(recovered.get_fills()) == 2
    assert recovered.ledger_snapshot()["positions"] == {"RELIANCE": 10}
    assert sum((r.charges.gross_turnover for r in recovered.get_fills()), Decimal(0)) == 1000


def test_current_owner_excludes_recovery_inspection(rig):
    from risk_execution.broker.paper_journal import PaperRecoveryError

    paper, _ = rig.broker()
    with pytest.raises(PaperRecoveryError, match="reconstruction failed"):
        rig.inspect(paper.journal_head)


def test_stop_cancellation_is_journaled_and_reconstructs_without_new_fill(rig):
    from domain.models.enums import OrderState
    from risk_execution.broker.adapters.governed_paper import AuthorizationDenied

    paper, session = rig.broker()
    status = paper.place_order(session, req("stopped"))
    rig.now = at(1)
    reports = paper.on_tick(tick(1, [lv(4, 100, 4, 100)]), now=rig.now)
    rig.append("STOP", {"reason": "synthetic operator stop"})
    rig.now = at(2)
    assert paper.on_tick(tick(2, [lv(100, 100, 100, 100)]), now=rig.now) == ()
    with pytest.raises(AuthorizationDenied):
        paper.place_order(session, req("stopped-new"))
    head = paper.journal_head
    rig.leases[-1].close()
    recovered = rig.inspect(head)
    assert recovered.get_fills() == reports
    assert recovered.order_statuses()[status.broker_order_id].state is OrderState.CANCELLED
    assert recovered.last_authority_denial == paper.last_authority_denial
    assert not hasattr(recovered, "place_order")
    assert not hasattr(recovered, "on_tick")


def test_cancellation_and_expiry_keep_original_fill_and_fee_state(rig):
    from dataclasses import replace

    from domain.models.enums import OrderState

    rig.config = replace(
        rig.config, assumptions=replace(rig.config.assumptions, order_ttl_seconds=Decimal(2))
    )
    # Separate test authorization after changing the explicitly bound configuration.
    rig.scope["authorization_id"] = "grant-ttl"
    rig.scope["configuration_hashes"]["broker"] = DurablePaperBroker.configuration_hash(
        rig.config, rig.model()
    )
    rig.append("AUTHORIZE", rig.scope)
    from governance.config.paper_authority import PaperSessionAuthority

    rig.authority = lambda: PaperSessionAuthority(
        rig.store, "grant-ttl", "session-1", rig.hashes, rig.head
    )
    paper, session = rig.broker()
    status = paper.place_order(session, req("ttl"))
    rig.now = at(1)
    fills = paper.on_tick(tick(1, [lv(4, 100, 4, 100)]), now=rig.now)
    rig.now = at(3)
    paper.heartbeat(rig.now)
    other = paper.place_order(session, req("cancel-empty"))
    paper.cancel_order(session, other.broker_order_id)
    head = paper.journal_head
    rig.leases[-1].close()
    recovered = rig.inspect(head)
    assert recovered.get_fills() == fills
    assert recovered.order_statuses()[status.broker_order_id].state is OrderState.CANCELLED
    assert recovered.order_statuses()[other.broker_order_id].state is OrderState.CANCELLED


def test_exact_order_retry_is_reconstructed_as_one_binding(rig):
    paper, session = rig.broker()
    first = paper.place_order(session, req("retry"))
    assert paper.place_order(session, req("retry")).duplicate
    head = paper.journal_head
    rig.leases[-1].close()
    view = rig.inspect(head)
    assert list(view.order_statuses()) == [first.broker_order_id]
    assert len(view.authorization_evidence()) == 1
    assert view.state_hash == paper.recovery_state_hash()


def test_changed_key_request_leaves_unresolved_intent_and_poisoned_writer(rig):
    from risk_execution.broker.interface import IdempotencyConflict
    from risk_execution.broker.paper_journal import ExecutionDurabilityError, PaperRecoveryError

    paper, session = rig.broker()
    paper.place_order(session, req("conflict"))
    head = paper.journal_head
    with pytest.raises(IdempotencyConflict):
        paper.place_order(session, req("conflict", qty=11))
    with pytest.raises(ExecutionDurabilityError, match="poisoned"):
        paper.place_order(session, req("blocked-after-conflict"))
    rig.leases[-1].close()
    with pytest.raises(PaperRecoveryError, match="unresolved execution intent"):
        rig.inspect(head)


@pytest.mark.parametrize("stage", ["INTENT", "EFFECT"])
def test_failed_journal_write_blocks_ack_and_future_execution(rig, monkeypatch, stage):
    from risk_execution.broker import paper_journal as module
    from risk_execution.broker.paper_journal import ExecutionDurabilityError, PaperRecoveryError

    paper, session = rig.broker()
    head = paper.journal_head
    original = module._sync_write

    def fail(path, document):
        if document["records"][-1]["body"]["kind"] == stage:
            raise OSError("synthetic disk full")
        original(path, document)

    monkeypatch.setattr(module, "_sync_write", fail)
    with pytest.raises(ExecutionDurabilityError) as failed:
        paper.place_order(session, req("failed-write"))
    assert failed.value.outcome_may_exist is (stage == "EFFECT")
    assert bool(paper.order_statuses(session)) is (stage == "EFFECT")
    with pytest.raises(ExecutionDurabilityError, match="poisoned"):
        paper.heartbeat(rig.now)
    with pytest.raises(ExecutionDurabilityError, match="poisoned"):
        paper.preflight()
    rig.leases[-1].close()
    if stage == "EFFECT":
        with pytest.raises(PaperRecoveryError, match="unresolved execution intent"):
            rig.inspect(head)
    else:
        assert rig.inspect(head).order_statuses() == {}


def test_directory_fsync_failure_after_effect_replace_is_ambiguous(rig, monkeypatch):
    import stat

    from risk_execution.broker import paper_journal as module
    from risk_execution.broker.paper_journal import ExecutionDurabilityError

    paper, session = rig.broker()
    head = paper.journal_head
    real_append = paper._journal._append
    original = module.os.fsync
    fail_directory = False

    def fsync(fd):
        if fail_directory and stat.S_ISDIR(module.os.fstat(fd).st_mode):
            raise OSError("synthetic directory sync failure")
        original(fd)

    def append(kind, payload, **kw):
        nonlocal fail_directory
        fail_directory = kind == "EFFECT"
        return real_append(kind, payload, **kw)

    monkeypatch.setattr(module.os, "fsync", fsync)
    monkeypatch.setattr(paper._journal, "_append", append)
    with pytest.raises(ExecutionDurabilityError) as failed:
        paper.place_order(session, req("unacknowledged"))
    assert failed.value.outcome_may_exist
    assert len(paper.order_statuses(session)) == 1
    fail_directory = False
    rig.leases[-1].close()
    # The fully persisted pair can be inspected, but no acknowledgement was returned
    # and neither the failed capability nor the session gate is reopened.
    assert len(rig.inspect(head).order_statuses()) == 1


def test_live_journal_rollback_poison_is_not_cleared_by_restoring_file(rig):
    from risk_execution.broker.paper_journal import FILENAME, ExecutionDurabilityError

    paper, session = rig.broker()
    path = rig.ledger / FILENAME
    before = path.read_bytes()
    paper.place_order(session, req("accepted"))
    after = path.read_bytes()
    path.write_bytes(before)
    rig.now = at(1)
    with pytest.raises(ExecutionDurabilityError, match="rolled back"):
        paper.on_tick(tick(1, [lv(10, 100, 10, 100)]), now=at(1))
    path.write_bytes(after)
    with pytest.raises(ExecutionDurabilityError, match="poisoned"):
        paper.place_order(session, req("still-blocked"))
    assert paper.get_fills(session) == ()


def test_capacity_is_reserved_before_executing_action(rig, monkeypatch):
    from risk_execution.broker import paper_journal as module
    from risk_execution.broker.paper_journal import ExecutionDurabilityError

    paper, session = rig.broker()
    monkeypatch.setattr(module, "MAX_RECORDS", 1)
    with pytest.raises(ExecutionDurabilityError) as failure:
        paper.place_order(session, req("no-capacity"))
    assert not failure.value.outcome_may_exist
    assert paper.order_statuses(session) == {}


def test_original_grant_cannot_authorize_durable_configuration(rig):
    from risk_execution.broker.adapters.governed_paper import (
        AuthorizationDenied,
        GovernedPaperBroker,
    )

    rig.scope["authorization_id"] = "old-component-grant"
    rig.scope["configuration_hashes"]["broker"] = GovernedPaperBroker.configuration_hash(
        rig.config, rig.model()
    )
    rig.append("AUTHORIZE", rig.scope)
    from governance.config.paper_authority import PaperSessionAuthority

    rig.authority = lambda: PaperSessionAuthority(
        rig.store, "old-component-grant", "session-1", rig.hashes, rig.head
    )
    paper, session = rig.broker()
    with pytest.raises(AuthorizationDenied, match="configuration"):
        paper.place_order(session, req("wrong-model"))
    assert paper.order_statuses(session) == {}


def test_missing_journal_is_not_repaired_by_constructor(rig):
    from risk_execution.broker.paper_journal import ExecutionDurabilityError

    authority = rig.authority()
    identity = DurablePaperBroker.session_identity(rig.config, rig.model(), authority)
    PaperSessionLease.initialize(rig.ledger, identity)
    lease = PaperSessionLease.acquire(rig.ledger, identity)
    rig.leases.append(lease)
    with pytest.raises(ExecutionDurabilityError, match="missing"):
        DurablePaperBroker(
            rig.config, rig.model(), authority=authority, clock=lambda: rig.now, lease=lease
        )
    assert not (rig.ledger / "paper-execution.json").exists()


def test_initialized_evidence_cannot_be_reset_before_or_after_use(rig):
    from risk_execution.broker.paper_journal import PaperRecoveryError

    paper, session = rig.broker()
    identity = rig.leases[-1].identity
    paper.place_order(session, req("used"))
    rig.leases[-1].close()
    with pytest.raises(PaperRecoveryError, match="cannot initialize"):
        PaperExecutionJournal.initialize(rig.ledger, identity)


def test_recovery_queries_do_not_expose_mutable_internal_state(rig):
    paper, session = rig.broker()
    paper.place_order(session, req("copy"))
    rig.now = at(1)
    paper.on_tick(tick(1, [lv(4, 100, 4, 100)]), now=rig.now)
    head = paper.journal_head
    rig.leases[-1].close()
    recovered = rig.inspect(head)
    ledger = recovered.ledger_snapshot()
    ledger["positions"].clear()
    fills = recovered.get_fills()
    fills[0].charges.schedule_notes.clear()
    assert recovered.ledger_snapshot()["positions"] == {"RELIANCE": 4}
    assert recovered.get_fills()[0].charges.schedule_notes


@pytest.mark.parametrize(
    "damage",
    [
        "missing",
        "truncated",
        "duplicate-field",
        "checksum",
        "coherent-tail",
        "symlink",
        "fifo",
        "oversized",
    ],
)
def test_bad_execution_evidence_never_produces_recovery_view(rig, damage):
    import json
    import os

    from risk_execution.broker import paper_journal as module
    from risk_execution.broker.paper_journal import PaperRecoveryError

    paper, session = rig.broker()
    paper.place_order(session, req("original"))
    head = paper.journal_head
    rig.leases[-1].close()
    path = rig.ledger / module.FILENAME
    document = json.loads(path.read_text())
    raw = path.read_bytes()
    if damage == "missing":
        path.unlink()
    elif damage == "truncated":
        path.write_bytes(raw[:-7])
    elif damage == "duplicate-field":
        path.write_text('{"schema": "one", "schema": "two"}')
    elif damage == "checksum":
        document["records"][0]["digest"] = "f" * 64
        path.write_text(json.dumps(document))
    elif damage == "coherent-tail":
        document["records"] = []
        path.write_text(json.dumps(document))
    elif damage == "symlink":
        other = path.with_name("copied.json")
        other.write_bytes(raw)
        path.unlink()
        path.symlink_to(other)
    elif damage == "fifo":
        path.unlink()
        os.mkfifo(path)
    elif damage == "oversized":
        path.write_bytes(b" " * (module.MAX_BYTES + 1))
    with pytest.raises(PaperRecoveryError):
        rig.inspect(head)


@pytest.mark.parametrize("field", ["after_state", "admissions", "result"])
def test_rehashed_but_false_effects_fail_replay_comparison(rig, field):
    import json

    from governance.config.paper_authority import digest
    from risk_execution.broker.paper_journal import FILENAME, PaperRecoveryError

    paper, session = rig.broker()
    paper.place_order(session, req("truth"))
    old_head = paper.journal_head
    rig.leases[-1].close()
    path = rig.ledger / FILENAME
    document = json.loads(path.read_text())
    effect = document["records"][1]
    effect["body"]["payload"][field] = "false-rehashed-evidence"
    effect["digest"] = digest(effect["body"])
    path.write_text(json.dumps(document))
    # A deliberately stale anchor permits reading the changed tail; replay must
    # still reject its impossible effects. This is not coherent forgery resistance.
    from risk_execution.broker.paper_journal import JournalHead

    intent_head = JournalHead(1, document["records"][0]["digest"])
    assert intent_head.sequence < old_head.sequence
    with pytest.raises(PaperRecoveryError, match="replay result"):
        rig.inspect(intent_head)


def test_config_change_refuses_replay_even_if_its_fields_did_not_affect_old_order(rig):
    from dataclasses import replace

    from risk_execution.broker.paper_journal import PaperRecoveryError

    paper, session = rig.broker()
    paper.place_order(session, req("config"))
    head = paper.journal_head
    rig.leases[-1].close()
    rig.config = replace(
        rig.config, assumptions=replace(rig.config.assumptions, extra_slippage_bps=Decimal(1))
    )
    # Supply the original ledger identity to reach the explicit broker config check.
    with pytest.raises(PaperRecoveryError, match="identity/pre-state"):
        inspect_paper_recovery(
            rig.ledger, rig.leases[-1].identity, rig.config, rig.model(), minimum_head=head
        )


@pytest.mark.parametrize("stage", ["INTENT", "EFFECT"])
def test_write_reached_disk_but_ack_failed_never_revives_writer(rig, monkeypatch, stage):
    from risk_execution.broker import paper_journal as module
    from risk_execution.broker.paper_journal import ExecutionDurabilityError, PaperRecoveryError

    paper, session = rig.broker()
    anchor = paper.journal_head
    original = module._sync_write

    def fail_after_replace(path, document):
        original(path, document)
        if document["records"][-1]["body"]["kind"] == stage:
            raise OSError("synthetic lost fsync acknowledgement")

    monkeypatch.setattr(module, "_sync_write", fail_after_replace)
    with pytest.raises(ExecutionDurabilityError):
        paper.place_order(session, req("uncertain-ack"))
    with pytest.raises(ExecutionDurabilityError, match="poisoned"):
        paper.heartbeat(rig.now)
    rig.leases[-1].close()
    if stage == "INTENT":
        with pytest.raises(PaperRecoveryError, match="unresolved"):
            rig.inspect(anchor)
    else:
        recovered = rig.inspect(anchor)
        assert len(recovered.order_statuses()) == 1
        assert recovered.get_fills() == ()


def test_intraday_brokerage_cap_and_accumulator_reconstruct_exactly(rig):
    from dataclasses import replace

    from governance.config.paper_authority import PaperSessionAuthority
    from shared.costs.models import TradeType

    rig.config = replace(
        rig.config, initial_cash_inr=Decimal(2000000), trade_type=TradeType.INTRADAY
    )
    rig.scope["authorization_id"] = "intraday-large"
    rig.scope["max_order_quantity"] = 10000
    rig.scope["configuration_hashes"]["broker"] = DurablePaperBroker.configuration_hash(
        rig.config, rig.model()
    )
    rig.append("AUTHORIZE", rig.scope)
    rig.authority = lambda: PaperSessionAuthority(
        rig.store, "intraday-large", "session-1", rig.hashes, rig.head
    )
    paper, session = rig.broker()
    paper.place_order(session, req("cap", qty=10000))
    for second in (1, 2):
        rig.now = at(second)
        paper.on_tick(tick(second, [lv(5000, 100, 5000, 100)]), now=rig.now)
    head = paper.journal_head
    state = paper.recovery_state_hash()
    rig.leases[-1].close()
    recovered = rig.inspect(head)
    assert recovered.state_hash == state
    assert sum((f.charges.brokerage for f in recovered.get_fills()), Decimal(0)) == 20
    assert [f.charges.brokerage for f in recovered.get_fills()] == [Decimal(20), Decimal(0)]


CHILD = r"""
import json, sys
from pathlib import Path
from decimal import Decimal
from governance.config.paper_authority import (
    ControlHead, OperatorControlStore, PaperSessionAuthority,
)
from governance.config.paper_session import (
    PaperSessionIdentity, PaperSessionLease, SessionRecoveryRequired,
)
from risk_execution.broker.adapters.durable_paper import DurablePaperBroker, inspect_paper_recovery
from risk_execution.broker.adapters.paper_internal import InternalPaperConfig
from risk_execution.broker import paper_journal as module
from risk_execution.broker.paper_journal import JournalHead, PaperRecoveryError
from shared.costs.neutral import IndiaNeutralCostModel
from shared.costs.schedule import INDIA_EQUITY_SCHEDULE_V2_VERIFIED as V2
from tests.slice13c.test_internal_paper_broker import A0, TEST_QUOTE_POLICY, at, req, tick, lv
spec = json.loads(Path(sys.argv[1]).read_text())
root = Path(spec['root'])
identity = PaperSessionIdentity(**spec['identity'])
config = InternalPaperConfig(
    'synthetic-governed', Decimal(1000000), A0, quote_policy=TEST_QUOTE_POLICY)
model = IndiaNeutralCostModel(V2.version_id)
mode = sys.argv[2]
if mode == 'inspect':
    try:
        view = inspect_paper_recovery(root, identity, config, model,
                    minimum_head=JournalHead(**spec['journal_head']))
        result = {'ok': True, 'state': view.state_hash, 'fills': len(view.get_fills()),
                  'cash': str(view.ledger_snapshot()['cash']),
                  'positions': view.ledger_snapshot()['positions'],
                  'admissions': len(view.authorization_evidence())}
    except PaperRecoveryError:
        result = {'ok': False}
    try:
        unexpected = PaperSessionLease.acquire(root, identity)
    except SessionRecoveryRequired:
        result['restart_blocked'] = True
    else:
        unexpected.close()
        result['restart_blocked'] = False
    print(json.dumps(result), flush=True)
    sys.exit(0)
store = OperatorControlStore(
    Path(spec['controls']), Path(spec['public_key']).read_bytes(), 'test-operator')
authority = PaperSessionAuthority(store, 'grant-1', 'session-1', spec['hashes'],
                                 ControlHead(**spec['control_head']))
clock = [at(0)]
lease = PaperSessionLease.acquire(root, identity)
paper = DurablePaperBroker(config, model, authority=authority, clock=lambda: clock[0], lease=lease)
session = paper.authenticate()
paper.place_order(session, req('crashed-partial'))
original = module._sync_write

def ready():
    _, head = module.read_execution_journal(root, identity)
    print(json.dumps({'ready': True, 'head': {'sequence': head.sequence, 'digest': head.digest},
                      'state': paper.recovery_state_hash()}), flush=True)
    sys.stdin.readline()
    raise RuntimeError('test child must be killed before this point')

def pause(path, document):
    kind = document['records'][-1]['body']['kind']
    if mode == 'before-intent' and kind == 'INTENT':
        ready()
    if mode == 'after-state' and kind == 'EFFECT':
        ready()
    original(path, document)
    if mode == 'after-intent' and kind == 'INTENT':
        ready()
    if mode == 'after-effect' and kind == 'EFFECT':
        ready()

module._sync_write = pause
clock[0] = at(1)
paper.on_tick(tick(1, [lv(4, 100, 4, 100)]), now=clock[0])
raise RuntimeError('test failed to stop at crash boundary')
"""


@pytest.mark.parametrize(
    "boundary", ["before-intent", "after-intent", "after-state", "after-effect"]
)
def test_sigkill_then_fresh_process_inspection_at_each_write_boundary(rig, boundary):
    import json
    import select
    import subprocess
    import sys
    from dataclasses import asdict

    identity = DurablePaperBroker.session_identity(rig.config, rig.model(), rig.authority())
    PaperSessionLease.initialize(rig.ledger, identity)
    PaperExecutionJournal.initialize(rig.ledger, identity)
    public = rig.ledger.parent / "child-operator.pub"
    public.write_bytes(rig.public)
    spec = {
        "root": str(rig.ledger),
        "identity": asdict(identity),
        "controls": str(rig.store.root),
        "public_key": str(public),
        "hashes": rig.hashes,
        "control_head": asdict(rig.head),
    }
    payload = rig.ledger.parent / "synthetic-child.json"
    payload.write_text(json.dumps(spec))
    child = subprocess.Popen(
        [sys.executable, "-c", CHILD, str(payload), boundary],
        stdin=subprocess.PIPE,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        text=True,
    )
    try:
        readable, _, _ = select.select([child.stdout], [], [], 15)
        assert readable, "child did not reach crash boundary"
        line = child.stdout.readline()
        if not line:
            _, error = child.communicate(timeout=5)
            pytest.fail("child exited before boundary: " + error)
        ready = json.loads(line)
        assert ready["ready"]
        child.kill()
        child.communicate(timeout=5)
        assert child.returncode < 0
        spec["journal_head"] = ready["head"]
        payload.write_text(json.dumps(spec))
        inspector = subprocess.run(
            [sys.executable, "-c", CHILD, str(payload), "inspect"],
            capture_output=True,
            text=True,
            timeout=15,
            check=True,
        )
        result = json.loads(inspector.stdout)
        assert result["restart_blocked"]
        assert result["ok"] is (boundary in ("before-intent", "after-effect"))
        if boundary == "after-effect":
            assert result["state"] == ready["state"]
            assert result["positions"] == {"RELIANCE": 4}
            assert result["fills"] == 1
            assert result["admissions"] == 2
        elif boundary == "before-intent":
            assert result["positions"] == {}
            assert result["fills"] == 0
    finally:
        if child.poll() is None:
            child.kill()
            child.communicate(timeout=5)


@pytest.mark.parametrize("failure_number", [1, 2])
def test_mandatory_journal_directory_sync_failure_is_not_acknowledged(
    rig, monkeypatch, failure_number
):
    from risk_execution.broker import paper_journal as module
    from risk_execution.broker.paper_journal import ExecutionDurabilityError, PaperRecoveryError

    paper, session = rig.broker()
    anchor = paper.journal_head
    original = module._sync_directory
    calls = 0

    def sync(root):
        nonlocal calls
        calls += 1
        if calls == failure_number:
            raise OSError("synthetic directory fsync failure")
        original(root)

    monkeypatch.setattr(module, "_sync_directory", sync)
    with pytest.raises(ExecutionDurabilityError) as failure:
        paper.place_order(session, req("fsync"))
    assert failure.value.outcome_may_exist is (failure_number == 2)
    assert len(paper.order_statuses(session)) == failure_number - 1
    rig.leases[-1].close()
    if failure_number == 1:
        with pytest.raises(PaperRecoveryError, match="unresolved"):
            rig.inspect(anchor)
    else:
        assert len(rig.inspect(anchor).order_statuses()) == 1


def test_unserializable_post_execution_effect_is_an_uncertain_outcome(rig, monkeypatch):
    from risk_execution.broker.adapters import durable_paper as module
    from risk_execution.broker.interface import OrderStatus
    from risk_execution.broker.paper_journal import ExecutionDurabilityError, PaperRecoveryError

    paper, session = rig.broker()
    anchor = paper.journal_head
    original = module.pack

    def pack(value):
        if isinstance(value, OrderStatus):
            raise ValueError("synthetic serialization failure")
        return original(value)

    monkeypatch.setattr(module, "pack", pack)
    with pytest.raises(ExecutionDurabilityError) as failure:
        paper.place_order(session, req("effect-exists"))
    assert failure.value.outcome_may_exist
    assert len(paper.order_statuses(session)) == 1
    rig.leases[-1].close()
    with pytest.raises(PaperRecoveryError, match="unresolved"):
        rig.inspect(anchor)


def test_byte_capacity_refusal_happens_before_broker_action(rig, monkeypatch):
    from risk_execution.broker import paper_journal as module
    from risk_execution.broker.paper_journal import ExecutionDurabilityError

    paper, session = rig.broker()
    monkeypatch.setattr(module, "MAX_BYTES", 5000)
    with pytest.raises(ExecutionDurabilityError) as failure:
        paper.place_order(session, req("no-byte-capacity"))
    assert not failure.value.outcome_may_exist
    assert not paper.order_statuses(session)
