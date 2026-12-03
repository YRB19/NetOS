"""Phase 3 component: signed operator controls at the paper execution boundary."""

import base64
import fcntl
import json
import subprocess
import sys
from dataclasses import replace
from decimal import Decimal

import pytest

from domain.models.enums import OrderState
from governance.config.paper_authority import (
    AuthorityError,
    ControlHead,
    OperatorControlStore,
    PaperSessionAuthority,
    canonical_bytes,
)
from governance.config.paper_session import PaperSessionLease
from research.harness.portfolio import ResearchPortfolio
from risk_execution.broker.adapters.governed_paper import (
    AuthorizationDenied,
    GovernedPaperBroker,
)
from risk_execution.broker.adapters.paper_internal import InternalPaperConfig
from risk_execution.order_lifecycle import (
    BrokerEvent,
    EventKind,
    EventStatus,
    OrderLifecycleManager,
    SubmitOutcome,
    event_from_fill_report,
)
from shared.costs import CostModel
from shared.costs.neutral import IndiaNeutralCostModel
from shared.costs.schedule import INDIA_EQUITY_SCHEDULE_V2_VERIFIED as V2
from shared.costs.schedule import ScheduleRegistry
from tests.slice13c.test_internal_paper_broker import (
    A0,
    TEST_QUOTE_POLICY,
    at,
    lv,
    req,
    tick,
)
from tests.unit._lifecycle_helpers import RRV, decision, request_for


@pytest.fixture
def operator_key(tmp_path):
    private = tmp_path / "TEST-ONLY-operator.key"
    public = tmp_path / "operator.pub"
    subprocess.run(
        [
            "openssl",
            "genpkey",
            "-algorithm",
            "RSA",
            "-pkeyopt",
            "rsa_keygen_bits:2048",
            "-out",
            str(private),
        ],
        capture_output=True,
        check=True,
        timeout=20,
    )
    subprocess.run(
        ["openssl", "pkey", "-in", str(private), "-pubout", "-out", str(public)],
        capture_output=True,
        check=True,
        timeout=20,
    )
    return private, public.read_bytes()


class Rig:
    def __init__(self, root, key):
        self.private, self.public = key
        self.now = at(0)
        self.store = OperatorControlStore(root, self.public, "test-operator")
        self.store.initialize()
        self.head = ControlHead(0, "0" * 64)
        self.config = InternalPaperConfig(
            "synthetic-governed", Decimal("1000000"), A0, quote_policy=TEST_QUOTE_POLICY
        )
        self.hashes = {name: "a" * 64 for name in ("strategy", "risk", "sizing", "data")}
        self.leases = []
        self.scope = {
            "authorization_id": "grant-1",
            "session_id": "session-1",
            "mode": "INTERNAL_PAPER",
            "currency": "INR",
            "instruments": ["RELIANCE"],
            "configuration_hashes": {
                **self.hashes,
                "broker": GovernedPaperBroker.configuration_hash(self.config, self.model()),
            },
            "valid_from": at(0).isoformat(),
            "expires_at": at(100).isoformat(),
            "max_order_quantity": 100,
        }

    def model(self):
        return IndiaNeutralCostModel(V2.version_id)

    def command(self, action, payload, *, issued_at=None, head=None):
        head = head or self.head
        body = {
            "schema": "paper-operator-command-v1",
            "sequence": head.sequence + 1,
            "previous": head.digest,
            "operator_id": "test-operator",
            "issued_at": (issued_at or self.now).isoformat(),
            "action": action,
            "payload": payload,
        }
        result = subprocess.run(
            ["openssl", "dgst", "-sha256", "-sign", str(self.private)],
            input=canonical_bytes(body),
            capture_output=True,
            check=True,
            timeout=20,
        )
        return {"body": body, "signature": base64.b64encode(result.stdout).decode()}

    def append(self, action, payload, **kw):
        self.head = self.store.append(self.command(action, payload, **kw))
        return self.head

    def authority(self, head=None):
        return PaperSessionAuthority(
            OperatorControlStore(self.store.root, self.public, "test-operator"),
            "grant-1",
            "session-1",
            self.hashes,
            head or self.head,
        )

    def broker(self, authority=None, *, ledger_root=None):
        authority = authority or self.authority()
        # These authority unit cases model separate synthetic ledgers when they
        # create multiple brokers. Ownership tests explicitly share one ledger root.
        root = ledger_root or self.store.root.parent / f"authority-unit-ledger-{len(self.leases)}"
        identity = GovernedPaperBroker.session_identity(self.config, self.model(), authority)
        try:
            if not root.exists():
                PaperSessionLease.initialize(root, identity)
            lease = PaperSessionLease.acquire(root, identity)
        except AuthorityError as exc:
            raise AuthorizationDenied(str(exc)) from exc
        self.leases.append(lease)
        paper = GovernedPaperBroker(
            self.config,
            self.model(),
            authority=authority,
            clock=lambda: self.now,
            lease=lease,
        )
        session = paper.authenticate()
        paper.set_simulated_time(self.now)
        return paper, session

    def close(self):
        for lease in self.leases:
            try:
                lease.close()
            except AuthorityError:
                pass  # Deliberately corrupted/poisoned temporary test ledgers stay closed.


@pytest.fixture
def rig(tmp_path, operator_key):
    value = Rig(tmp_path / "controls", operator_key)
    yield value
    value.close()


def test_missing_authorization_blocks_before_any_broker_order(rig):
    paper, session = rig.broker()
    with pytest.raises(AuthorizationDenied):
        paper.place_order(session, req("queued"))
    assert paper.order_statuses(session) == {}
    assert paper.ledger_snapshot()["positions"] == {}


def test_revocation_after_risk_approval_blocks_queued_order(rig):
    rig.append("AUTHORIZE", rig.scope)
    paper, session = rig.broker()
    queued = req("already-approved")
    rig.append("REVOKE", {"authorization_id": "grant-1", "reason": "operator revoked"})
    with pytest.raises(AuthorizationDenied):
        paper.place_order(session, queued)
    assert paper.order_statuses(session) == {}


def test_restart_preserves_stop_and_cancels_partial_remainder(rig):
    rig.append("AUTHORIZE", rig.scope)
    paper, session = rig.broker()
    status = paper.place_order(session, req("partial"))
    rig.now = at(1)
    reports = paper.on_tick(tick(1, [lv(4, 100, 4, 100)]), now=rig.now)
    before = paper.ledger_snapshot()
    stopped_head = rig.append("STOP", {"reason": "operator stop"})
    rig.now = at(2)
    assert paper.on_tick(tick(2, [lv(100, 100, 100, 100)]), now=rig.now) == ()
    assert paper.get_order_status(session, status.broker_order_id).state is OrderState.CANCELLED
    assert paper.get_fills(session) == reports
    assert paper.ledger_snapshot() == before
    fresh, fresh_session = rig.broker(rig.authority(stopped_head))
    with pytest.raises(AuthorizationDenied):
        fresh.place_order(fresh_session, req("after-restart"))


def test_valid_preflight_grants_no_cached_future_permission(rig):
    rig.append("AUTHORIZE", rig.scope)
    paper, session = rig.broker()
    assert paper.preflight().authorization_id == "grant-1"
    rig.append("STOP", {"reason": "stopped after startup"})
    with pytest.raises(AuthorizationDenied):
        paper.place_order(session, req("preflight-is-not-a-permit"))


@pytest.mark.parametrize("second", [-1, 100, 101])
def test_not_yet_valid_and_expired_authorizations_block(rig, second):
    rig.append("AUTHORIZE", rig.scope)
    paper, session = rig.broker()
    rig.now = at(second)
    with pytest.raises(AuthorizationDenied):
        paper.place_order(session, req("time"))
    assert paper.order_statuses(session) == {}


@pytest.mark.parametrize("name", ["strategy", "risk", "sizing", "data"])
def test_each_expected_configuration_hash_is_bound(rig, name):
    rig.append("AUTHORIZE", rig.scope)
    rig.hashes[name] = "b" * 64
    paper, session = rig.broker()
    with pytest.raises(AuthorizationDenied, match="configuration"):
        paper.place_order(session, req("mismatched"))


@pytest.mark.parametrize(
    "field,value", [("label", "other-account"), ("initial_cash_inr", Decimal("2000000"))]
)
def test_real_broker_configuration_is_bound(rig, field, value):
    rig.append("AUTHORIZE", rig.scope)
    rig.config = replace(rig.config, **{field: value})
    paper, session = rig.broker()
    with pytest.raises(AuthorizationDenied, match="configuration"):
        paper.place_order(session, req("changed-broker"))


def test_actual_fee_rates_are_bound_even_under_the_same_version_id(rig):
    rig.append("AUTHORIZE", rig.scope)
    paper, session = rig.broker()
    schedule = replace(V2, brokerage_delivery_flat=Decimal("50"))  # deliberate tampering
    paper._neutral = IndiaNeutralCostModel(
        V2.version_id, CostModel(ScheduleRegistry({V2.version_id: schedule}))
    )
    with pytest.raises(AuthorizationDenied, match="configuration"):
        paper.place_order(session, req("changed-rates"))


@pytest.mark.parametrize(
    "changes", [{"instrument_id": "TCS"}, {"quantity": 101}, {"quantity": 1.5}]
)
def test_order_must_fit_signed_instrument_and_quantity_scope(rig, changes):
    rig.append("AUTHORIZE", rig.scope)
    paper, session = rig.broker()
    with pytest.raises(AuthorizationDenied, match="scope"):
        paper.place_order(session, replace(req("scope"), **changes))
    assert paper.order_statuses(session) == {}


def test_stop_is_observed_by_independent_heartbeat_without_market_data(rig):
    rig.append("AUTHORIZE", rig.scope)
    paper, session = rig.broker()
    order = paper.place_order(session, req("resting"))
    rig.append("STOP", {"reason": "no feed required"})
    rig.now = at(1)
    statuses = paper.heartbeat(rig.now)
    assert len(statuses) == 1
    assert statuses[0].state is OrderState.CANCELLED
    assert statuses[0].broker_order_id == order.broker_order_id
    assert paper.heartbeat(rig.now) == ()


def test_missing_control_files_never_initialize_or_grant_permission(rig):
    rig.append("AUTHORIZE", rig.scope)
    paper, session = rig.broker()
    rig.store.path.unlink()
    with pytest.raises(AuthorizationDenied):
        paper.place_order(session, req("missing"))
    assert not rig.store.path.exists()


@pytest.mark.parametrize("broken", [b"{", b'{"schema":"x","schema":"y","events":[]}'])
def test_corrupted_and_duplicate_field_controls_block_without_repair(rig, broken):
    rig.append("AUTHORIZE", rig.scope)
    paper, session = rig.broker()
    rig.store.path.write_bytes(broken)
    with pytest.raises(AuthorizationDenied):
        paper.place_order(session, req("corrupted"))
    assert rig.store.path.read_bytes() == broken


def test_signed_body_tampering_and_missing_signatures_cannot_authorize(rig):
    command = rig.command("AUTHORIZE", rig.scope)
    command["body"]["payload"]["max_order_quantity"] = 999
    with pytest.raises(AuthorityError, match="signature"):
        rig.store.append(command)
    command = rig.command("AUTHORIZE", rig.scope)
    command["signature"] = ""
    with pytest.raises(AuthorityError):
        rig.store.append(command)
    assert json.loads(rig.store.path.read_text())["events"] == []


def test_wrong_pinned_operator_key_and_absent_verifier_fail_closed(rig):
    rig.append("AUTHORIZE", rig.scope)
    for key, executable in [(b"invalid public key", "openssl"), (rig.public, "/no/openssl")]:
        store = OperatorControlStore(rig.store.root, key, "test-operator", executable=executable)
        authority = PaperSessionAuthority(store, "grant-1", "session-1", rig.hashes, rig.head)
        paper, session = rig.broker(authority)
        with pytest.raises(AuthorizationDenied):
            paper.place_order(session, req("no-trust"))


def test_stop_cannot_be_cleared_by_replaying_old_authorization(rig):
    old = rig.command("AUTHORIZE", rig.scope)
    rig.head = rig.store.append(old)
    rig.append("STOP", {"reason": "stop is durable"})
    with pytest.raises(AuthorityError):
        rig.store.append(old)
    with pytest.raises(AuthorityError, match="reused"):
        rig.append("AUTHORIZE", rig.scope)
    assert len(json.loads(rig.store.path.read_text())["events"]) == 2


def test_only_new_explicit_authorization_can_follow_stop(rig):
    rig.append("AUTHORIZE", rig.scope)
    paper, session = rig.broker()
    rig.append("STOP", {"reason": "stop"})
    new_scope = {**rig.scope, "authorization_id": "grant-2"}
    rig.append("AUTHORIZE", new_scope)
    with pytest.raises(AuthorizationDenied):
        paper.place_order(session, req("old-grant"))
    authority = PaperSessionAuthority(
        OperatorControlStore(rig.store.root, rig.public, "test-operator"),
        "grant-2",
        "session-1",
        rig.hashes,
        rig.head,
    )
    new, new_session = rig.broker(authority)
    assert new.place_order(new_session, req("new-grant")).state is OrderState.ACKNOWLEDGED


def test_anchor_detects_tail_deletion_after_fresh_authority_construction(rig):
    rig.append("AUTHORIZE", rig.scope)
    before_stop = rig.store.path.read_bytes()
    stopped_head = rig.append("STOP", {"reason": "retain this head outside runtime"})
    rig.store.path.write_bytes(before_stop)
    fresh, session = rig.broker(rig.authority(stopped_head))
    with pytest.raises(AuthorizationDenied, match="rollback"):
        fresh.place_order(session, req("truncated-stop"))


def test_reader_remembers_an_observed_head_even_if_startup_anchor_is_older(rig):
    rig.append("AUTHORIZE", rig.scope)
    paper, session = rig.broker()
    before_stop = rig.store.path.read_bytes()
    rig.append("STOP", {"reason": "observed stop"})
    with pytest.raises(AuthorizationDenied):
        paper.place_order(session, req("observes-stop"))
    rig.store.path.write_bytes(before_stop)
    with pytest.raises(AuthorizationDenied, match="rollback"):
        paper.place_order(session, req("rollback"))


def test_malformed_signed_commands_do_not_replace_last_good_controls(rig):
    rig.append("AUTHORIZE", rig.scope)
    before = rig.store.path.read_bytes()
    invalid = {**rig.scope, "mode": "LIVE", "authorization_id": "new"}
    with pytest.raises(AuthorityError):
        rig.append("AUTHORIZE", invalid)
    assert rig.store.path.read_bytes() == before
    with pytest.raises(AuthorityError):
        rig.store.initialize()
    assert rig.store.path.read_bytes() == before


def test_control_history_has_explicit_byte_and_event_capacity(rig, monkeypatch):
    monkeypatch.setattr("governance.config.paper_authority.MAX_EVENTS", 2)
    rig.append("AUTHORIZE", rig.scope)
    before = rig.store.path.read_bytes()
    with pytest.raises(AuthorityError, match="capacity"):
        rig.append("AUTHORIZE", {**rig.scope, "authorization_id": "new-grant"})
    assert rig.store.path.read_bytes() == before
    rig.append("STOP", {"reason": "reserved capacity always permits a stop"})
    with pytest.raises(AuthorityError, match="capacity"):
        rig.append("AUTHORIZE", {**rig.scope, "authorization_id": "new-grant"})
    monkeypatch.setattr("governance.config.paper_authority.MAX_BYTES", 20)
    paper, session = rig.broker()
    with pytest.raises(AuthorizationDenied, match="capacity"):
        paper.place_order(session, req("oversized"))


def test_exclusive_operator_append_cannot_cross_an_active_execution_permit(rig):
    rig.append("AUTHORIZE", rig.scope)
    authority = rig.authority()
    with authority.permit(rig.now, rig.scope["configuration_hashes"]["broker"]):
        with rig.store.lock_path.open("rb") as handle:
            with pytest.raises(BlockingIOError):
                fcntl.flock(handle.fileno(), fcntl.LOCK_EX | fcntl.LOCK_NB)
    rig.append("STOP", {"reason": "can commit after execution boundary releases"})


def test_fresh_process_reads_signed_stop_and_blocks_new_submission(rig):
    rig.append("AUTHORIZE", rig.scope)
    head = rig.append("STOP", {"reason": "fresh process check"})
    script = """
import json,sys
from governance.config.paper_authority import (
    ControlHead, OperatorControlStore, PaperSessionAuthority,
)
from governance.config.paper_session import PaperSessionLease
from risk_execution.broker.adapters.governed_paper import GovernedPaperBroker, AuthorizationDenied
from risk_execution.broker.adapters.paper_internal import InternalPaperConfig
from shared.costs.neutral import IndiaNeutralCostModel
from tests.slice13c.test_internal_paper_broker import A0, TEST_QUOTE_POLICY, at, req
from decimal import Decimal
args=json.loads(sys.argv[1])
store=OperatorControlStore(args['root'], args['public'].encode(), 'test-operator')
authority=PaperSessionAuthority(store, 'grant-1', 'session-1', args['hashes'],
                               ControlHead(args['sequence'],args['digest']))
config=InternalPaperConfig('synthetic-governed', Decimal('1000000'), A0,
                           quote_policy=TEST_QUOTE_POLICY)
model=IndiaNeutralCostModel(args['schedule'])
identity=GovernedPaperBroker.session_identity(config,model,authority)
PaperSessionLease.initialize(args['ledger'],identity)
lease=PaperSessionLease.acquire(args['ledger'],identity)
paper=GovernedPaperBroker(config, model, authority=authority, clock=lambda: at(2), lease=lease)
try:
    paper.place_order(paper.authenticate(),req('fresh-process'))
except AuthorizationDenied:
    assert not paper.order_statuses(paper.authenticate())
    print('BLOCKED_BY_DURABLE_STOP')
else:
    raise AssertionError('fresh process forgot operator stop')
finally:
    lease.close()
"""
    result = subprocess.run(
        [
            sys.executable,
            "-c",
            script,
            json.dumps(
                {
                    "root": str(rig.store.root),
                    "public": rig.public.decode(),
                    "hashes": rig.hashes,
                    "sequence": head.sequence,
                    "digest": head.digest,
                    "schedule": V2.version_id,
                    "ledger": str(rig.store.root.parent / "child-authority-unit-ledger"),
                }
            ),
        ],
        capture_output=True,
        text=True,
        timeout=20,
    )
    assert result.returncode == 0, result.stderr
    assert result.stdout.strip() == "BLOCKED_BY_DURABLE_STOP"


def test_partial_fill_can_settle_once_after_stop_and_new_risk_is_blocked(rig):
    rig.append("AUTHORIZE", rig.scope)
    paper, session = rig.broker()
    manager = OrderLifecycleManager(RRV, lambda: rig.now)
    approval = decision(10)
    request = request_for(approval, 10, inst="RELIANCE", key="partial-settlement")
    submission = manager.submit(request, approval, paper, session)
    assert submission.outcome is SubmitOutcome.ACCEPTED
    rig.now = at(1)
    (report,) = paper.on_tick(tick(1, [lv(4, 100, 4, 100)]), now=rig.now)
    rig.append("STOP", {"reason": "fill already exists but has not reached portfolio"})
    rig.now = at(2)
    paper.heartbeat(rig.now)
    event = event_from_fill_report(report)
    assert manager.apply_event(event).status is EventStatus.APPLIED
    portfolio = ResearchPortfolio(Decimal("1000000"))
    for _ in range(2):
        portfolio.apply_fill(
            report.fill.fill_id, "RELIANCE", "BUY", 4, Decimal(100), report.charges.total_cost
        )
    manager.mark_portfolio_applied(report.fill.fill_id)
    assert manager.apply_event(event).status is EventStatus.DUPLICATE_IGNORED
    assert (
        manager.apply_event(
            BrokerEvent(
                EventKind.CANCEL_CONFIRMED,
                report.broker_order_id,
                request.idempotency_key,
            )
        ).status
        is EventStatus.APPLIED
    )
    assert portfolio.cash == paper.ledger_snapshot()["cash"]
    assert portfolio.quantity("RELIANCE") == 4
    assert manager.fills_pending_portfolio_application() == ()
    approval = decision(10)
    new = request_for(approval, 10, inst="RELIANCE", key="stopped-new-risk")
    assert manager.submit(new, approval, paper, session).outcome is SubmitOutcome.LOCAL_FAILURE
    assert len(paper.order_statuses(session)) == 1


def test_failure_after_acceptance_keeps_ambiguous_submission_semantics(rig, monkeypatch):
    rig.append("AUTHORIZE", rig.scope)
    paper, session = rig.broker()
    manager = OrderLifecycleManager(RRV, lambda: rig.now)
    original = fcntl.flock

    def fail_unlock_after_acceptance(descriptor, operation):
        if operation == fcntl.LOCK_UN and paper.order_statuses(session):
            raise OSError("synthetic lock-release failure after acceptance")
        return original(descriptor, operation)

    monkeypatch.setattr(fcntl, "flock", fail_unlock_after_acceptance)
    approval = decision(10)
    request = request_for(approval, 10, inst="RELIANCE", key="ambiguous")
    result = manager.submit(request, approval, paper, session)
    assert result.outcome is SubmitOutcome.UNCERTAIN
    assert manager.halted
    assert len(paper.order_statuses(session)) == 1


def test_clock_mismatch_or_rollback_cannot_create_a_fill(rig):
    rig.append("AUTHORIZE", rig.scope)
    paper, session = rig.broker()
    paper.place_order(session, req("clock"))
    rig.now = at(1)
    with pytest.raises(AuthorizationDenied):
        paper.on_tick(tick(1, [lv(100, 100, 100, 100)]), now=at(0))
    assert paper.get_fills(session) == ()
    paper.heartbeat(at(1))
    rig.now = at(0)
    with pytest.raises(AuthorizationDenied):
        paper.place_order(session, req("clock-rollback"))
    assert paper.get_fills(session) == ()


def test_write_failure_never_acknowledges_a_stop_or_rewrites_history(rig, monkeypatch):
    rig.append("AUTHORIZE", rig.scope)
    before = rig.store.path.read_bytes()

    def fail_write(*args):
        raise OSError("synthetic disk full")

    monkeypatch.setattr("governance.config.paper_authority.write_json_atomic", fail_write)
    with pytest.raises(OSError, match="disk full"):
        rig.append("STOP", {"reason": "failed stop request is not a committed stop"})
    assert rig.store.path.read_bytes() == before


def test_expiry_prevents_resting_orders_from_filling_at_the_exact_boundary(rig):
    rig.append("AUTHORIZE", rig.scope)
    paper, session = rig.broker()
    order = paper.place_order(session, req("expires"))
    rig.now = at(100)
    assert paper.on_tick(tick(100, [lv(100, 100, 100, 100)]), now=rig.now) == ()
    assert paper.get_order_status(session, order.broker_order_id).state is OrderState.CANCELLED
    assert paper.get_fills(session) == ()
    assert paper.ledger_snapshot()["cash"] == Decimal("1000000")


@pytest.mark.parametrize(
    "changes",
    [
        {"mode": "LIVE"},
        {"currency": "USD"},
        {"max_order_quantity": True},
        {"max_order_quantity": 0},
        {"expires_at": at(0).isoformat()},
    ],
)
def test_even_signed_live_or_invalid_permission_cannot_be_installed(rig, changes):
    with pytest.raises(AuthorityError):
        rig.append("AUTHORIZE", {**rig.scope, **changes})
    assert json.loads(rig.store.path.read_text())["events"] == []


def test_revocation_applies_to_the_next_fill_and_duplicate_submission(rig):
    rig.append("AUTHORIZE", rig.scope)
    paper, session = rig.broker()
    request = req("revoked-resting")
    order = paper.place_order(session, request)
    rig.append("REVOKE", {"authorization_id": "grant-1", "reason": "revoke all activity"})
    with pytest.raises(AuthorizationDenied):
        paper.place_order(session, request)
    rig.now = at(1)
    assert paper.on_tick(tick(1, [lv(100, 100, 100, 100)]), now=rig.now) == ()
    assert paper.get_order_status(session, order.broker_order_id).state is OrderState.CANCELLED
    assert paper.get_fills(session) == ()


def test_byte_capacity_reserves_space_for_stop(rig, monkeypatch):
    rig.append("AUTHORIZE", rig.scope)
    size = rig.store.path.stat().st_size
    monkeypatch.setattr("governance.config.paper_authority.MAX_BYTES", size + 8192)
    with pytest.raises(AuthorityError, match="capacity"):
        rig.append("AUTHORIZE", {**rig.scope, "authorization_id": "new"})
    rig.append("STOP", {"reason": "x" * 500})
    with rig.store.read(rig.head) as state:
        assert state.grant is None


def test_order_and_fill_evidence_bind_the_actual_control_head(rig):
    first = rig.append("AUTHORIZE", rig.scope)
    paper, session = rig.broker()
    request = req("evidence")
    paper.place_order(session, request)
    assert paper.place_order(session, request).duplicate
    rig.now = at(1)
    second = rig.append("REVOKE", {"authorization_id": "unrelated", "reason": "other grant"})
    (report,) = paper.on_tick(tick(1, [lv(100, 100, 100, 100)]), now=rig.now)
    order, fill = paper.authorization_evidence()
    assert (order.kind, order.effect_id, order.control_digest) == (
        "ORDER",
        request.idempotency_key,
        first.digest,
    )
    assert (fill.kind, fill.effect_id, fill.control_digest) == (
        "FILL",
        report.fill.fill_id,
        second.digest,
    )
    assert fill.authorization_id == "grant-1"
    assert fill.session_id == "session-1"
    assert fill.broker_configuration_hash == rig.scope["configuration_hashes"]["broker"]
    payload = paper.assumptions_payload()
    assert payload["governed_execution_policy"] == "signed-private-paper-session-v2"
    assert payload["operator_authority"]["operator_key_sha256"] == fill.operator_key_sha256


def test_signed_control_chronology_cannot_move_backward(rig):
    rig.append("AUTHORIZE", rig.scope)
    rig.now = at(2)
    rig.append("REVOKE", {"authorization_id": "other", "reason": "later command"})
    before = rig.store.path.read_bytes()
    with pytest.raises(AuthorityError, match="chronology"):
        rig.append("STOP", {"reason": "backdated command"}, issued_at=at(1))
    assert rig.store.path.read_bytes() == before
