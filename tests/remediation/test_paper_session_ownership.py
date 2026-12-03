"""Phase 3: only one owner, and no empty-ledger restart after possible effects."""

import json
import os
import select
import stat
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from dataclasses import asdict, replace

import pytest

from governance.config.paper_authority import PaperSessionAuthority
from governance.config.paper_session import (
    PaperSessionIdentity,
    PaperSessionLease,
    SessionOwnershipError,
    SessionRecoveryRequired,
)
from risk_execution.broker.adapters.governed_paper import AuthorizationDenied, GovernedPaperBroker
from tests.remediation.test_paper_authority import Rig
from tests.remediation.test_paper_authority import operator_key as operator_key
from tests.slice13c.test_internal_paper_broker import at, lv, req, tick


class OwnershipRig(Rig):
    def broker(self, authority=None):
        return super().broker(authority, ledger_root=self.store.root.parent / "same-ledger")


@pytest.fixture
def rig(tmp_path, operator_key):
    value = OwnershipRig(tmp_path / "controls", operator_key)
    yield value
    value.close()


def test_second_broker_cannot_place_under_the_same_session_grant(rig):
    rig.append("AUTHORIZE", rig.scope)
    first, first_session = rig.broker()
    first.place_order(first_session, req("owner-one"))
    with pytest.raises(AuthorizationDenied):
        second, second_session = rig.broker()
        second.place_order(second_session, req("owner-two"))


def test_fresh_broker_cannot_forget_a_partial_fill_and_start_empty(rig):
    rig.append("AUTHORIZE", rig.scope)
    first, session = rig.broker()
    first.place_order(session, req("partial"))
    rig.now = at(1)
    first.on_tick(tick(1, [lv(4, 100, 4, 100)]), now=rig.now)
    assert first.ledger_snapshot()["positions"] == {"RELIANCE": 4}
    with pytest.raises(AuthorizationDenied):
        restarted, new_session = rig.broker()
        restarted.place_order(new_session, req("empty-restart"))


@pytest.fixture
def ledger(tmp_path):
    root = tmp_path / "ledger"
    identity = PaperSessionIdentity("synthetic-account", "session-1", "a" * 64)
    PaperSessionLease.initialize(root, identity)
    return root, identity


def acquire(ledger):
    return PaperSessionLease.acquire(*ledger)


def test_unused_lease_can_close_and_be_acquired_again(ledger):
    with acquire(ledger) as lease:
        binding = lease.bind(ledger[1])
        lease.require_owner(binding)
    with acquire(ledger) as lease:
        lease.bind(ledger[1])
    assert json.loads((ledger[0] / "session-owner.json").read_text())["body"]["phase"] == "FRESH"


def test_second_lease_is_refused_even_in_the_same_process(ledger):
    with acquire(ledger):
        with pytest.raises(SessionOwnershipError, match="already owned"):
            acquire(ledger)


def test_other_thread_cannot_act_or_close_the_owner_lease(rig):
    rig.append("AUTHORIZE", rig.scope)
    paper, session = rig.broker()
    lease = rig.leases[-1]

    def other_thread():
        with pytest.raises(AuthorizationDenied):
            paper.place_order(session, req("wrong-thread"))
        with pytest.raises(SessionOwnershipError, match="thread"):
            lease.close()

    with ThreadPoolExecutor(max_workers=1) as executor:
        executor.submit(other_thread).result(timeout=5)
    assert paper.order_statuses(session) == {}
    assert paper.place_order(session, req("right-thread")).quantity == 10


def test_possible_mutation_requires_recovery_even_after_orderly_close(ledger):
    with acquire(ledger) as lease:
        binding = lease.bind(ledger[1])
        lease.admit(binding)
        lease.admit(binding)
    marker = json.loads((ledger[0] / "session-owner.json").read_text())
    assert marker["body"]["phase"] == "RECOVERY_REQUIRED"
    with pytest.raises(SessionRecoveryRequired):
        acquire(ledger)
    with pytest.raises(SessionOwnershipError):
        PaperSessionLease.initialize(*ledger)
    assert json.loads((ledger[0] / "session-owner.json").read_text()) == marker


def test_one_lease_cannot_bind_two_brokers(rig):
    rig.append("AUTHORIZE", rig.scope)
    first, session = rig.broker()
    with pytest.raises(AuthorizationDenied, match="one matching broker"):
        GovernedPaperBroker(
            rig.config,
            rig.model(),
            authority=rig.authority(),
            clock=lambda: rig.now,
            lease=rig.leases[-1],
        )
    assert first.place_order(session, req("original-owner")).quantity == 10


def test_valid_signed_grant_cannot_bypass_an_absent_lease(rig):
    rig.append("AUTHORIZE", rig.scope)
    paper = GovernedPaperBroker(
        rig.config, rig.model(), authority=rig.authority(), clock=lambda: rig.now
    )
    session = paper.authenticate()
    with pytest.raises(AuthorizationDenied, match="lease"):
        paper.preflight()
    with pytest.raises(AuthorizationDenied, match="lease"):
        paper.place_order(session, req("unowned"))
    rig.now = at(1)
    with pytest.raises(AuthorizationDenied, match="lease"):
        paper.on_tick(tick(1, [lv(10, 100, 10, 100)]), now=rig.now)
    assert paper.order_statuses(session) == {}


def test_released_broker_cannot_mutate_but_original_reports_remain_readable(rig):
    rig.append("AUTHORIZE", rig.scope)
    paper, session = rig.broker()
    status = paper.place_order(session, req("released"))
    rig.now = at(1)
    reports = paper.on_tick(tick(1, [lv(4, 100, 4, 100)]), now=rig.now)
    before = paper.ledger_snapshot()
    rig.leases[-1].close()
    for operation in (
        lambda: paper.place_order(session, req("stale-owner")),
        lambda: paper.cancel_order(session, status.broker_order_id),
        lambda: paper.heartbeat(rig.now),
        lambda: paper.on_tick(tick(1, [lv(100, 100, 100, 100)]), now=rig.now),
    ):
        with pytest.raises(AuthorizationDenied):
            operation()
    assert paper.get_fills(session) == reports
    assert paper.ledger_snapshot() == before


def test_new_authorization_does_not_erase_recovery_requirement(rig):
    rig.append("AUTHORIZE", rig.scope)
    paper, session = rig.broker()
    paper.place_order(session, req("prior"))
    rig.leases[-1].close()
    rig.append("AUTHORIZE", {**rig.scope, "authorization_id": "grant-2"})
    authority = PaperSessionAuthority(rig.store, "grant-2", "session-1", rig.hashes, rig.head)
    with pytest.raises(AuthorizationDenied, match="recovery"):
        rig.broker(authority)


@pytest.mark.parametrize(
    "changes", [{"account_id": "other"}, {"session_id": "other"}, {"configuration_hash": "b" * 64}]
)
def test_identity_mismatch_cannot_acquire_or_reset_the_ledger(ledger, changes):
    with pytest.raises(SessionOwnershipError, match="identity"):
        PaperSessionLease.acquire(ledger[0], replace(ledger[1], **changes))
    with acquire(ledger):
        pass


def test_canonical_directory_aliases_share_one_lock(ledger, tmp_path):
    alias = tmp_path / "alias"
    alias.symlink_to(ledger[0], target_is_directory=True)
    with acquire(ledger):
        with pytest.raises(SessionOwnershipError, match="already owned"):
            PaperSessionLease.acquire(alias, ledger[1])


@pytest.mark.parametrize("broken", [b"{", b"x" * 16385, b'{"body":{},"body":{},"checksum":"x"}'])
def test_invalid_marker_blocks_without_repair(ledger, broken):
    path = ledger[0] / "session-owner.json"
    path.write_bytes(broken)
    with pytest.raises(SessionOwnershipError):
        acquire(ledger)
    assert path.read_bytes() == broken


def test_missing_storage_is_never_initialized_by_acquire(ledger, tmp_path):
    missing = tmp_path / "missing"
    with pytest.raises(SessionOwnershipError):
        PaperSessionLease.acquire(missing, ledger[1])
    assert not missing.exists()
    (ledger[0] / "session-owner.json").unlink()
    with pytest.raises(SessionOwnershipError):
        acquire(ledger)
    assert not (ledger[0] / "session-owner.json").exists()


def test_nonregular_marker_is_rejected_without_blocking_on_a_fifo(ledger):
    path = ledger[0] / "session-owner.json"
    path.unlink()
    os.mkfifo(path)
    with pytest.raises(SessionOwnershipError, match="regular"):
        acquire(ledger)


def test_marker_symlink_is_not_followed(ledger, tmp_path):
    path = ledger[0] / "session-owner.json"
    preserved = path.read_bytes()
    other = tmp_path / "unrelated.json"
    other.write_bytes(preserved)
    path.unlink()
    path.symlink_to(other)
    with pytest.raises(SessionOwnershipError):
        acquire(ledger)
    assert other.read_bytes() == preserved


def test_marker_rollback_poisoning_prevents_reuse_after_files_are_restored(ledger):
    lease = acquire(ledger)
    binding = lease.bind(ledger[1])
    old = lease.path.read_bytes()
    lease.admit(binding)
    latest = lease.path.read_bytes()
    lease.path.write_bytes(old)
    with pytest.raises(SessionOwnershipError):
        lease.admit(binding)
    lease.path.write_bytes(latest)
    with pytest.raises(SessionOwnershipError):
        lease.admit(binding)
    with pytest.raises(SessionOwnershipError):
        lease.close()
    with pytest.raises(SessionRecoveryRequired):
        acquire(ledger)


def test_lock_file_replacement_does_not_create_a_new_authorized_owner(ledger):
    lease = acquire(ledger)
    binding = lease.bind(ledger[1])
    lease.admit(binding)
    lease.lock_path.unlink()
    lease.lock_path.touch()
    with pytest.raises(SessionOwnershipError):
        lease.admit(binding)
    with pytest.raises(SessionRecoveryRequired):
        acquire(ledger)
    with pytest.raises(SessionOwnershipError):
        lease.close()


def clean_broker(rig):
    authority = rig.authority()
    root = rig.store.root.parent / "clean-ledger"
    identity = GovernedPaperBroker.session_identity(rig.config, rig.model(), authority)
    PaperSessionLease.initialize(root, identity)
    lease = PaperSessionLease.acquire(root, identity)
    rig.leases.append(lease)
    broker = GovernedPaperBroker(
        rig.config, rig.model(), authority=authority, clock=lambda: rig.now, lease=lease
    )
    return broker, broker.authenticate(), lease


def test_marker_write_failure_blocks_the_first_order_and_poisons_owner(rig, monkeypatch):
    rig.append("AUTHORIZE", rig.scope)
    paper, session, lease = clean_broker(rig)

    def disk_full(*args):
        raise OSError("synthetic disk full before order")

    with monkeypatch.context() as patch:
        patch.setattr("governance.config.paper_session.write_json_atomic", disk_full)
        with pytest.raises(AuthorizationDenied):
            paper.place_order(session, req("must-not-send"))
    assert paper.order_statuses(session) == {}
    assert paper.ledger_snapshot()["positions"] == {}
    with pytest.raises(AuthorizationDenied):
        paper.place_order(session, req("cannot-unpoison"))
    with pytest.raises(SessionOwnershipError):
        lease.close()
    with pytest.raises(SessionRecoveryRequired):
        PaperSessionLease.acquire(lease.root, lease.identity)


def test_directory_sync_failure_after_marker_replace_still_blocks_action(rig, monkeypatch):
    rig.append("AUTHORIZE", rig.scope)
    paper, session, lease = clean_broker(rig)
    original = os.fsync

    def fail_directory(descriptor):
        if stat.S_ISDIR(os.fstat(descriptor).st_mode):
            raise OSError("synthetic directory fsync failure")
        return original(descriptor)

    with monkeypatch.context() as patch:
        patch.setattr(os, "fsync", fail_directory)
        with pytest.raises(AuthorizationDenied):
            paper.place_order(session, req("unacknowledged-durability"))
    assert paper.order_statuses(session) == {}
    assert json.loads(lease.path.read_text())["body"]["phase"] == "DIRTY"
    with pytest.raises(SessionOwnershipError):
        lease.close()
    with pytest.raises(SessionRecoveryRequired):
        PaperSessionLease.acquire(lease.root, lease.identity)


CHILD_BROKER = """
import json,sys
from decimal import Decimal
from governance.config.paper_authority import ControlHead,OperatorControlStore,PaperSessionAuthority
from governance.config.paper_session import PaperSessionLease,SessionOwnershipError
from risk_execution.broker.adapters.governed_paper import GovernedPaperBroker
from risk_execution.broker.adapters.paper_internal import InternalPaperConfig
from shared.costs.neutral import IndiaNeutralCostModel
from tests.slice13c.test_internal_paper_broker import A0,TEST_QUOTE_POLICY,at,req,tick,lv
args=json.loads(sys.argv[1])
store=OperatorControlStore(args['controls'],args['public'].encode(),'test-operator')
authority=PaperSessionAuthority(store,'grant-1','session-1',args['hashes'],
                               ControlHead(args['sequence'],args['digest']))
model=IndiaNeutralCostModel(args['schedule'])
config=InternalPaperConfig('synthetic-governed',Decimal('1000000'),A0,
                           quote_policy=TEST_QUOTE_POLICY)
identity=GovernedPaperBroker.session_identity(config,model,authority)
with authority.permit(at(0),GovernedPaperBroker.configuration_hash(config,model)):
    pass
try:
    lease=PaperSessionLease.acquire(args['ledger'],identity)
except SessionOwnershipError:
    print('BLOCKED',flush=True)
    sys.exit(0)
if args['mode']=='partial':
    clock={'now':at(0)}
    paper=GovernedPaperBroker(config,model,authority=authority,clock=lambda:clock['now'],lease=lease)
    paper.place_order(paper.authenticate(),req('child-order'))
    clock['now']=at(1)
    reports=paper.on_tick(tick(1,[lv(4,100,4,100)]),now=clock['now'])
    assert len(reports)==1 and paper.ledger_snapshot()['positions']=={'RELIANCE':4}
print('READY',flush=True)
sys.stdin.readline()
lease.close()
"""


def child_args(rig, root, mode):
    from shared.costs.schedule import INDIA_EQUITY_SCHEDULE_V2_VERIFIED as V2

    return [
        sys.executable,
        "-c",
        CHILD_BROKER,
        json.dumps(
            {
                "controls": str(rig.store.root),
                "public": rig.public.decode(),
                "hashes": rig.hashes,
                "sequence": rig.head.sequence,
                "digest": rig.head.digest,
                "ledger": str(root),
                "schedule": V2.version_id,
                "mode": mode,
            }
        ),
    ]


def test_second_process_with_valid_grant_is_refused_while_owner_is_live(rig):
    rig.append("AUTHORIZE", rig.scope)
    paper, session = rig.broker()
    paper.place_order(session, req("live-owner"))
    result = subprocess.run(
        child_args(rig, rig.leases[-1].root, "attempt"), capture_output=True, text=True, timeout=15
    )
    assert result.returncode == 0, result.stderr
    assert result.stdout.strip() == "BLOCKED"
    assert len(paper.order_statuses(session)) == 1


@pytest.mark.parametrize("mode,phase", [("unused", "OPEN"), ("partial", "DIRTY")])
def test_killed_owner_cannot_be_replaced_by_an_empty_broker(rig, mode, phase):
    rig.append("AUTHORIZE", rig.scope)
    identity = GovernedPaperBroker.session_identity(rig.config, rig.model(), rig.authority())
    root = rig.store.root.parent / "crash-ledger"
    PaperSessionLease.initialize(root, identity)
    process = subprocess.Popen(
        child_args(rig, root, mode),
        stdin=subprocess.PIPE,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        text=True,
    )
    try:
        ready, _, _ = select.select([process.stdout], [], [], 15)
        assert ready, "child did not reach the owned execution boundary"
        line = process.stdout.readline().strip()
        assert line == "READY", line
        process.kill()
        process.communicate(timeout=10)
    finally:
        if process.poll() is None:
            process.kill()
            process.communicate(timeout=10)
    assert json.loads((root / "session-owner.json").read_text())["body"]["phase"] == phase
    with pytest.raises(SessionRecoveryRequired):
        PaperSessionLease.acquire(root, identity)
    result = subprocess.run(
        child_args(rig, root, "attempt"), capture_output=True, text=True, timeout=15
    )
    assert result.returncode == 0, result.stderr
    assert result.stdout.strip() == "BLOCKED"


def test_forked_child_cannot_use_or_unlock_the_parent_capability(ledger):
    script = """
import json,os,sys
from governance.config.paper_session import (
    PaperSessionIdentity,PaperSessionLease,SessionOwnershipError,
)
args=json.loads(sys.argv[1])
identity=PaperSessionIdentity(**args['identity'])
lease=PaperSessionLease.acquire(args['root'],identity)
binding=lease.bind(identity)
pid=os.fork()
if pid==0:
    try:
        lease.admit(binding)
    except SessionOwnershipError:
        lease.close()
        os._exit(0)
    os._exit(1)
_,status=os.waitpid(pid,0)
assert os.waitstatus_to_exitcode(status)==0
try:
    PaperSessionLease.acquire(args['root'],identity)
except SessionOwnershipError:
    pass
else:
    raise AssertionError('child released the parent lock')
lease.require_owner(binding)
lease.close()
with PaperSessionLease.acquire(args['root'],identity):
    pass
print('FORK_BLOCKED_PARENT_RETAINED')
"""
    result = subprocess.run(
        [
            sys.executable,
            "-c",
            script,
            json.dumps({"root": str(ledger[0]), "identity": asdict(ledger[1])}),
        ],
        capture_output=True,
        text=True,
        timeout=15,
    )
    assert result.returncode == 0, result.stderr
    assert result.stdout.strip() == "FORK_BLOCKED_PARENT_RETAINED"
