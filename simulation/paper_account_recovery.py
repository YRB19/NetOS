"""Read-only account receipts plus exact observed-risk reconstruction (ADR-51)."""

from dataclasses import asdict, dataclass, field

from risk_execution.broker.paper_journal import read_execution_journal
from risk_execution.broker.startup_authority import account_inspection
from simulation.paper_feed_journal import POLICY as FEED_POLICY
from simulation.paper_feed_journal import read_feed_journal
from simulation.paper_risk_journal import FILENAME, RiskMemoryError, read_risk_journal
from simulation.paper_risk_memory import RecoveredRiskMemory, inspect_risk_memory
from simulation.paper_settlement import _read, digest
from simulation.paper_startup import bind_paper_configuration


@dataclass(frozen=True)
class RecoveredAccountSession:
    account_head: object
    risk: RecoveredRiskMemory
    evidence_hash: str
    execution_reopen_allowed: bool = field(default=False, init=False)


def inspect_account_session(
    root,
    identity,
    config,
    model,
    *,
    authority,
    account_minimum_head,
    requests,
    account_policy,
    **components,
):
    """Account -> ledger -> controls lock order; no repair, lease or execution permit.

    Minima for all four local histories come from the externally retained account history.
    A closed receipt is necessary; independently reconstruct the full local evidence too.
    """
    import json
    from pathlib import Path

    from risk_execution.broker.paper_journal import JournalHead

    with account_inspection(account_policy, root, identity, authority, account_minimum_head) as (
        document,
        account_head,
        heads,
    ):
        arguments = {**components, "account_policy": account_policy}
        result = inspect_risk_memory(
            root,
            identity,
            config,
            model,
            authority=authority,
            requests=requests,
            **{f"{name}_minimum_head": JournalHead(**head) for name, head in heads.items()},
            **arguments,
        )
        # Hold account ownership while rechecking the local histories. The joint risk
        # inspector already excludes ledger writers while reconstructing semantics;
        # take that same guard again for receipt/prefix comparison to exclude a race.
        from risk_execution.broker.adapters.durable_paper import locked_paper_recovery

        with locked_paper_recovery(root, identity, config, model, minimum_head=result.broker_head):
            bound = bind_paper_configuration(config, model, **arguments)
            broker, _ = read_execution_journal(root, identity)
            settlement, _ = _read(root, identity, bound.risk_rule_version_id)
            feed, _ = read_feed_journal(
                root,
                {
                    "policy": FEED_POLICY,
                    "identity": asdict(identity),
                    "configuration": json.loads(bound.feed_configuration),
                },
            )
            # Read the expected header from configured values rather than trust file content.
            from simulation.paper_risk_journal import POLICY

            risk, _ = read_risk_journal(
                root,
                {
                    "policy": POLICY,
                    "identity": asdict(identity),
                    "configuration": bound.hashes,
                    "broker_hash": bound.broker_hash,
                    "dispatch_policy": components["dispatch_policy"],
                },
            )
            tables = {}
            for name, doc, genesis in (
                ("broker", broker, digest({k: broker[k] for k in ("schema", "identity")})),
                ("settlement", settlement, "0" * 64),
                ("feed", feed, digest(feed["header"])),
                ("risk", risk, digest(risk["header"])),
            ):
                tables[name] = {
                    0: genesis,
                    **{r["body"]["sequence"]: r["digest"] for r in doc["records"]},
                }
                if asdict(getattr(result, f"{name}_head")) != heads[name]:
                    raise RiskMemoryError("account receipt does not cover exact final history")
                if (
                    tables[name].get(heads[name]["sequence"]) != heads[name]["digest"]
                    or max(tables[name]) != heads[name]["sequence"]
                ):
                    raise RiskMemoryError("account inspection local suffix changed")
            for record in document["records"]:
                body, payload = record["body"], record["body"]["payload"]
                if "heads" not in payload:
                    continue
                for name, head in payload["heads"].items():
                    if tables[name].get(head["sequence"]) != head["digest"]:
                        raise RiskMemoryError(
                            "external account receipt is not a verified journal prefix"
                        )
                sequence = payload["heads"]["risk"]["sequence"]
                if body["kind"] == "INTENT":
                    local_intent = risk["records"][sequence]["body"]["payload"]
                    if local_intent["action"] != payload["action"]:
                        raise RiskMemoryError("account/local risk action mismatch")
                if body["kind"] in {"INTENT", "EFFECT"}:
                    local_record = risk["records"][
                        sequence if body["kind"] == "INTENT" else sequence - 1
                    ]
                    expected = {k: v for k, v in payload["heads"].items() if k != "risk"}
                    if digest(local_record["body"]["payload"]["heads"]) != digest(expected):
                        raise RiskMemoryError("account/local action heads mismatch")
            # No local byte is changed by this verifier.
            if not (Path(root) / FILENAME).is_file():
                raise RiskMemoryError("risk evidence disappeared")
        return RecoveredAccountSession(
            account_head,
            result,
            digest({"account_head": asdict(account_head), "risk_evidence": result.evidence_hash}),
        )
