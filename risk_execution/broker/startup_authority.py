"""Read-only current operator checks; no startup verdict is an execution capability."""

from contextlib import contextmanager
from dataclasses import dataclass
from datetime import datetime

from governance.config.paper_authority import AuthorityError, PaperSessionAuthority
from risk_execution.broker.adapters.durable_paper import DurablePaperBroker


class StartupAuthorityError(RuntimeError):
    def __init__(self, code):
        super().__init__(code)
        self.code = code


@dataclass(frozen=True)
class CurrentStartupAuthority:
    authorization_id: str
    session_id: str
    control_sequence: int
    control_digest: str
    operator_key_sha256: str
    instruments: frozenset[str]
    max_order_quantity: int
    valid_from: datetime
    expires_at: datetime


@contextmanager
def current_startup_authority(authority, identity, config, model, hashes, *, now):
    """Hold a shared control lock under an already-held ledger recovery guard."""
    if not isinstance(authority, PaperSessionAuthority):
        raise StartupAuthorityError("AUTHORITY_DENIED")
    if dict(hashes) != authority.identity_payload()["configuration_hashes"]:
        raise StartupAuthorityError("CONFIGURATION_MISMATCH")
    if identity != DurablePaperBroker.session_identity(config, model, authority):
        raise StartupAuthorityError("SESSION_IDENTITY_MISMATCH")
    try:
        with authority.permit(now, DurablePaperBroker.configuration_hash(config, model)) as permit:
            yield CurrentStartupAuthority(
                permit.grant.authorization_id,
                permit.grant.session_id,
                permit.head.sequence,
                permit.head.digest,
                permit.operator_key_sha256,
                frozenset(permit.grant.instruments),
                permit.grant.max_order_quantity,
                permit.grant.valid_from,
                permit.grant.expires_at,
            )
    except AuthorityError as exc:
        raise StartupAuthorityError("AUTHORITY_DENIED") from exc


@contextmanager
def owned_dispatch_lease(root, identity):
    """Acquire and close on the dispatcher writer thread; preserve thread/fork isolation."""
    from governance.config.paper_session import PaperSessionLease

    with PaperSessionLease.acquire(root, identity) as lease:
        yield lease


def authority_clock_view(authority):
    """Same read-only trust root/receipt and grant, separate monotonic clock domain."""
    if not isinstance(authority, PaperSessionAuthority):
        raise StartupAuthorityError("AUTHORITY_DENIED")
    return PaperSessionAuthority(
        authority._store,
        authority._authorization,
        authority._session,
        authority._hashes,
        authority._minimum,
    )


def account_policy_artifact(policy):
    from governance.config.paper_account import AccountBindingError, AccountLedgerPolicy
    from shared.versioning.runtime_artifact import runtime_artifact

    if type(policy) is not AccountLedgerPolicy:
        raise AccountBindingError("concrete account-ledger policy required")
    return runtime_artifact(policy, policy.configuration_payload())


def require_account_owner(policy, account_lease, root, identity):
    from pathlib import Path

    from governance.config.paper_account import AccountBindingError, AccountLedgerLease

    if policy is None and account_lease is None:
        return
    if (
        type(account_lease) is not AccountLedgerLease
        or account_lease.store.policy != policy
        or account_lease.store.identity != identity
        or Path(root).resolve() != policy.ledger_root
    ):
        raise AccountBindingError("strict account session requires its owning account capability")
    account_lease.check()


@contextmanager
def owned_account_binding(policy, root, identity, authority, minimum):
    """Account lock precedes ledger ownership and then control locks."""
    from pathlib import Path

    from governance.config.paper_account import AccountBindingError, AccountLedgerStore

    if policy is None:
        if minimum is not None:
            raise AccountBindingError("an account receipt requires its signed policy")
        yield None
        return
    account_policy_artifact(policy)
    if (
        Path(root).resolve() != policy.ledger_root
        or authority.identity_payload()["operator_id"] != policy.operator_id
        or authority.identity_payload()["operator_key_sha256"]
        != policy.configuration_payload()["operator_key_sha256"]
    ):
        raise AccountBindingError("dispatcher account/root/operator mismatch")
    with AccountLedgerStore(policy, identity).acquire(minimum) as lease:
        yield lease


@contextmanager
def account_inspection(policy, root, identity, authority, minimum):
    from pathlib import Path

    from governance.config.paper_account import AccountBindingError, AccountLedgerStore

    account_policy_artifact(policy)
    if (
        Path(root).resolve() != policy.ledger_root
        or authority.identity_payload()["operator_id"] != policy.operator_id
        or authority.identity_payload()["operator_key_sha256"]
        != policy.configuration_payload()["operator_key_sha256"]
    ):
        raise AccountBindingError("inspection account/root/operator mismatch")
    with AccountLedgerStore(policy, identity).inspect(minimum) as view:
        yield view


@contextmanager
def verified_dispatch_windows(authority, identity, config, model, hashes):
    """Historical signed windows for inspection, including histories ending in STOP.

    Called under the exclusive recovery guard, then holds the shared control lock.
    This deliberately yields evidence rather than a live execution permit.
    """
    from dataclasses import asdict

    from governance.config.paper_authority import SessionGrant, digest

    if not isinstance(authority, PaperSessionAuthority):
        raise StartupAuthorityError("AUTHORITY_DENIED")
    if dict(hashes) != authority.identity_payload()[
        "configuration_hashes"
    ] or identity != DurablePaperBroker.session_identity(config, model, authority):
        raise StartupAuthorityError("SESSION_IDENTITY_MISMATCH")
    store = authority._store
    with store._lock():
        document, _ = store._load(authority._minimum)
        active, windows = None, {}
        for envelope in document["events"]:
            body = envelope["body"]
            action, payload = body["action"], body["payload"]
            if action == "AUTHORIZE":
                active = SessionGrant.parse(payload)
            elif action == "STOP" or (
                active is not None and payload["authorization_id"] == active.authorization_id
            ):
                active = None
            if active is None:
                continue
            if (
                active.authorization_id != authority._authorization
                or active.session_id != authority._session
                or dict(active.hashes)
                != {**hashes, "broker": DurablePaperBroker.configuration_hash(config, model)}
            ):
                continue
            window = asdict(
                CurrentStartupAuthority(
                    active.authorization_id,
                    active.session_id,
                    body["sequence"],
                    digest(envelope),
                    authority.identity_payload()["operator_key_sha256"],
                    frozenset(active.instruments),
                    active.max_order_quantity,
                    active.valid_from,
                    active.expires_at,
                )
            )
            window["instruments"] = sorted(active.instruments)
            for key in ("valid_from", "expires_at"):
                window[key] = window[key].isoformat()
            windows[(body["sequence"], digest(envelope))] = (window, body["issued_at"])
        yield windows


def paper_session_identity_payload(identity):
    """Expose a validated public identity without exposing governance mutation APIs."""
    from dataclasses import asdict

    from governance.config.paper_session import PaperSessionIdentity

    if type(identity) is not PaperSessionIdentity:
        raise StartupAuthorityError("SESSION_IDENTITY_MISMATCH")
    return asdict(identity)


def paper_operating_layout(policy, root, identity, authority):
    """Public storage locations/caps only; no account claim or mutation capability."""
    from pathlib import Path

    from governance.config import paper_account, paper_authority

    account_policy_artifact(policy)
    if (
        Path(root).resolve() != policy.ledger_root
        or authority.identity_payload()["operator_id"] != policy.operator_id
        or authority.identity_payload()["operator_key_sha256"]
        != policy.configuration_payload()["operator_key_sha256"]
    ):
        raise StartupAuthorityError("OPERATING_ACCOUNT_MISMATCH")
    store = paper_account.AccountLedgerStore(policy, identity)
    controls = authority._store
    return {
        "roots": {
            "ledger": str(policy.ledger_root),
            "account": str(policy.registry_root),
            "controls": str(controls.root.resolve()),
        },
        "account_path": str(store.path),
        "account_max_records": paper_account.MAX_RECORDS,
        "account_max_bytes": paper_account.MAX_BYTES,
        "control_path": str(controls.path),
        "control_max_bytes": paper_authority.MAX_BYTES,
        "control_max_events": paper_authority.MAX_EVENTS,
        "control_stop_reserve_bytes": paper_authority.STOP_RESERVE_BYTES,
        "protected_files": [
            str(store.path),
            str(store.lock_path),
            str(controls.path),
            str(controls.lock_path),
            str(policy.ledger_root / "session-owner.json"),
            str(policy.ledger_root / "session-owner.lock"),
        ],
    }


@contextmanager
def fresh_paper_evidence(policy, root, identity, authority, minimum):
    """Exclude account/ledger writers, inspect unused evidence, and leave every byte intact."""
    from governance.config.paper_account import AccountLedgerStore, _AccountLock
    from governance.config.paper_session import PaperSessionLease
    from risk_execution.broker.paper_journal import read_execution_journal

    paper_operating_layout(policy, root, identity, authority)
    store = AccountLedgerStore(policy, identity)
    with _AccountLock(store) as lock:
        document, head, phase, _ = store._read(minimum)
        if phase != "UNUSED":
            raise StartupAuthorityError("ACCOUNT_ALREADY_USED")
        with PaperSessionLease.recovery_guard(root, identity) as marker:
            if marker["phase"] != "FRESH":
                raise StartupAuthorityError("LEDGER_ALREADY_USED")
            broker, broker_head = read_execution_journal(root, identity)
            if broker_head.sequence != 0 or broker["records"]:
                raise StartupAuthorityError("PRIOR_BROKER_EVIDENCE_PRESENT")
            yield {"sequence": head.sequence, "digest": head.digest}
            lock.check()
            if store._read(head)[:2] != (document, head):
                raise StartupAuthorityError("PREFLIGHT_ACCOUNT_CHANGED")


@contextmanager
def current_preflight_authority(authority, identity, config, model, hashes, *, now):
    """Fail promptly on a busy control writer; keep lock order account -> ledger -> controls."""
    import fcntl
    import os
    import stat

    if not isinstance(authority, PaperSessionAuthority):
        raise StartupAuthorityError("AUTHORITY_DENIED")
    path = authority._store.lock_path
    try:
        fd = os.open(path, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK | os.O_CLOEXEC)
        with os.fdopen(fd, "rb") as handle:
            opened = os.fstat(handle.fileno())
            if not stat.S_ISREG(opened.st_mode):
                raise StartupAuthorityError("UNSAFE_CONTROL_LOCK")
            fcntl.flock(handle.fileno(), fcntl.LOCK_SH | fcntl.LOCK_NB)
            with current_startup_authority(
                authority, identity, config, model, hashes, now=now
            ) as current:
                yield current
            final = path.stat(follow_symlinks=False)
            if (opened.st_dev, opened.st_ino) != (final.st_dev, final.st_ino):
                raise StartupAuthorityError("CONTROL_LOCK_CHANGED")
    except OSError as exc:
        raise StartupAuthorityError("CONTROL_BUSY_OR_UNAVAILABLE") from exc
