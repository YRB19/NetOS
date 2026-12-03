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
