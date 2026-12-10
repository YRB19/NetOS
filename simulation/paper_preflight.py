"""Read-only operator-bound first-start inspection; no report grants execution."""

import json
import os
from dataclasses import asdict, dataclass, field
from datetime import timedelta
from pathlib import Path

from data.live.observation import _utc
from risk_execution.broker.startup_authority import (
    current_preflight_authority,
    fresh_paper_evidence,
    paper_operating_layout,
)
from shared.versioning.runtime_artifact import canonical
from simulation.paper_dispatcher import dispatcher_policy
from simulation.paper_operating_limits import OperatingLimitError, storage_headroom
from simulation.paper_startup import bind_paper_configuration


@dataclass(frozen=True)
class OperatorPreflight:
    local_checks_passed: bool
    blocking_reasons: tuple[str, ...]
    evidence: bytes = b"{}"
    execution_allowed: bool = field(default=False, init=False)
    operating_lane_qualified: bool = field(default=False, init=False)
    remaining_gates: tuple[str, ...] = (
        "OPERATOR_DEPLOYMENT_AND_RETENTION_UNVERIFIED",
        "PROVIDER_PERMISSION_UNVERIFIED",
        "ACTIVE_SESSION_CAPTURE_UNVERIFIED",
    )


def assess_operator_preflight(
    root, identity, config, model, *, authority, account_minimum_head, clock, **components
):
    try:
        started = clock()
        _utc("preflight time", started)
        dispatch = components.get("dispatch_policy")
        if (
            not isinstance(dispatch, dict)
            or not {"operating", "supervision"} <= dispatch.keys()
            or components.get("feature_policy") is None
        ):
            raise OperatingLimitError("STRICT_PREFLIGHT_POLICY_REQUIRED")
        actual_dispatch = dispatcher_policy(
            timedelta(microseconds=dispatch["action_timeout_us"]),
            timedelta(microseconds=dispatch["heartbeat_interval_us"]),
            supervision_policy=dispatch["supervision"],
            operating_policy=dispatch["operating"],
            intraday_policy=dispatch.get("intraday"),
        )
        if actual_dispatch != dispatch:
            raise OperatingLimitError("DISPATCH_POLICY_MISMATCH")
        bound = bind_paper_configuration(config, model, **components)
        if components["risk_config"].permitted_account_scope != identity.account_id:
            raise OperatingLimitError("ACCOUNT_SCOPE_MISMATCH")
        layout = paper_operating_layout(components.get("account_policy"), root, identity, authority)
        layout["roots"]["monitor"] = dispatch["supervision"]["receipt_root"]
        layout["monitor_max_checks"] = dispatch["supervision"]["max_checks"]
        metrics = storage_headroom(dispatch["operating"], layout, fresh=True)
        with fresh_paper_evidence(
            components["account_policy"], root, identity, authority, account_minimum_head
        ) as fresh:
            with current_preflight_authority(
                authority, identity, config, model, bound.hashes, now=started
            ) as current:
                ended = clock()
                _utc("preflight completion", ended)
                if (
                    ended < started
                    or bind_paper_configuration(config, model, **components) != bound
                ):
                    raise OperatingLimitError("PREFLIGHT_INPUT_CHANGED")
                storage_headroom(dispatch["operating"], layout, fresh=True)
                with current_preflight_authority(
                    authority, identity, config, model, bound.hashes, now=ended
                ):
                    pass
                evidence = {
                    "schema": "paper-operator-preflight-v1",
                    "started_at": started.isoformat(),
                    "completed_at": ended.isoformat(),
                    "configuration_hashes": bound.hashes,
                    "broker_hash": bound.broker_hash,
                    "account_head": fresh,
                    "control_receipt": [current.control_sequence, current.control_digest],
                    "operator_key_sha256": current.operator_key_sha256,
                    "instruments": sorted(current.instruments),
                    "max_order_quantity": current.max_order_quantity,
                    "grant_expires_at": current.expires_at.isoformat(),
                    "operating_policy": dispatch["operating"],
                    "storage": metrics,
                }
        return OperatorPreflight(True, (), canonical(evidence))
    except Exception as exc:
        return OperatorPreflight(False, (getattr(exc, "code", type(exc).__name__),))


def write_preflight_report(result, output):
    if type(result) is not OperatorPreflight:
        raise ValueError("concrete operator preflight required")
    document = asdict(result)
    document["evidence"] = json.loads(result.evidence)
    output = Path(output)
    with output.open("x") as stream:
        json.dump(document, stream, indent=2, allow_nan=False)
        stream.write("\n")
        stream.flush()
        os.fsync(stream.fileno())
    descriptor = os.open(output.parent, os.O_RDONLY | os.O_DIRECTORY)
    try:
        os.fsync(descriptor)
    finally:
        os.close(descriptor)
