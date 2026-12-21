"""Trusted local promotion transaction: ledger, source, registry and review evidence."""

import hashlib
import re
from dataclasses import asdict

from nina.sps.layers.governance.modules.approval_gates import require_tested_review
from nina.sps.layers.software_dna.modules.capability_model import Capability
from nina.sps.layers.verification.modules.validation.priority_tasks import verify_priority

CAPABILITY_ID = "task.prioritize"
SOURCE_PATH = "generated/task_priority.py"


def source_digest(source):
    return hashlib.sha256(source.encode()).hexdigest()


def capability_for(source, verification):
    sha = source_digest(source)
    revision = source_digest(f"{CAPABILITY_ID}:{sha}:{verification['suite_sha256']}")
    return Capability(
        capability_id=CAPABILITY_ID,
        intent="Classify and order persisted tasks by deadline status",
        owner="L8.capability_creation",
        inputs=(),
        output="task rows with priority category",
        source_path=SOURCE_PATH,
        source_sha256=sha,
        verification_contract=verification["suite"],
        revision_id=revision,
        origin="generated",
    )


def _head(records):
    return records[-1]["event_hash"] if records else ""


def _run(records, run_id):
    run = [row for row in records if row["run_id"] == run_id]
    if not run:
        raise ValueError("Unknown research run.")
    return run


class PriorityLifecycle:
    """Persist the approved module as immutable data and restore it on each request."""

    def __init__(self, dispatcher, ledger):
        self.dispatcher = dispatcher
        self.ledger = ledger

    @staticmethod
    def active_record(records):
        active = None
        for record in records:
            kind = record["event"]["kind"]
            if kind == "priority_activated":
                active = record
            elif kind == "priority_reverted":
                active = None
        return active

    def restore(self, records=None):
        # Fail closed even when ledger integrity cannot be established.
        self.dispatcher.restore_priority(None)
        records = self.ledger.records() if records is None else records
        active = self.active_record(records)
        if active is None:
            self.dispatcher.restore_priority(None)
            return None
        details = active["event"]["details"]
        source = details["source"]
        verification = verify_priority(source)
        capability = capability_for(source, verification)
        stored = details["capability"]
        # Canonicalize tuple fields written as JSON arrays.
        if (
            not verification["passed"]
            or stored != {**asdict(capability), "inputs": list(capability.inputs)}
        ):
            self.dispatcher.restore_priority(None)
            raise ValueError("Active priority revision could not be revalidated.")
        self.dispatcher.restore_priority(capability, source)
        return capability

    def propose(self, run_id, source, *, provider, model):
        records = self.ledger.records()
        run = _run(records, run_id)
        initial = run[0]["event"]["details"]
        if (
            run[-1]["event"]["kind"] != "growth_decision"
            or initial["decision"]["operation"] != "create"
            or self.active_record(records) is not None
        ):
            raise ValueError("A fresh witnessed creation gap is required.")
        # Only approved local routes. No prompts, endpoint URLs or credentials in logs.
        if provider not in ("ollama", "colibri") or not re.fullmatch(r"[A-Za-z0-9_.:/-]{1,128}", model):
            raise ValueError("Choose a configured local coding model.")
        if not isinstance(source, str):
            raise ValueError("A source module is required.")
        verification = verify_priority(source)
        details = {
            "capability_id": CAPABILITY_ID, "source_path": SOURCE_PATH,
            "source_sha256": source_digest(source), "verification": verification,
            "baseline_snapshot_id": initial["baseline_snapshot_id"],
            "baseline_priority": {
                "suite": verification["suite"], "outcome": initial["outcome"],
                "passed": False, "reason": "Priority operation was unavailable; no result to score.",
            },
            "model": {"provider": provider, "model": model},
            "prior_revision_id": None, "documentation_sync": "not_promoted",
        }
        if verification["passed"]:
            capability = capability_for(source, verification)
            # Deterministic local review delta. Never changes repository files.
            details.update({
                "source": source, "candidate_revision_id": capability.revision_id,
                "status_delta": (
                    f"| task.prioritize | generated | {capability.revision_id} | "
                    f"{verification['suite']} | {len(verification['checks'])} checks passed |\n"
                ),
                "approval": "required",
            })
        else:
            details["approval"] = "blocked"
        kind = "candidate_tested" if verification["passed"] else "candidate_failed"
        return self.ledger.append(kind, details, run_id=run_id, expected_head=_head(records))

    def approve(self, run_id, review_hash):
        records = self.ledger.records()
        record = _run(records, run_id)[-1]
        details = require_tested_review(record, review_hash)
        if self.active_record(records) is not None:
            raise ValueError("Active registry changed; request another review.")
        evidence = verify_priority(details["source"])
        if (
            not evidence["passed"] or evidence["suite_sha256"] != details["verification"]["suite_sha256"]
            or source_digest(details["source"]) != details["source_sha256"]
        ):
            raise ValueError("Candidate or trusted acceptance suite changed; review again.")
        capability = capability_for(details["source"], evidence)
        if capability.revision_id != details["candidate_revision_id"]:
            raise ValueError("Candidate revision identity is stale.")
        # The whole commit is a single atomic append, including the exact
        # reviewed source, registry identity and proposed local STATUS delta.
        activated = self.ledger.append("priority_activated", {
            **details, "capability": asdict(capability),
            "resulting_revision_id": capability.revision_id,
            "approval": "explicit", "review_event_id": record["event_id"],
            "review_event_hash": review_hash,
            "verification_on_approval": evidence,
            "documentation_sync": "local_reviewed_delta_repo_unpublished",
            "requirements": {
                "C02": "explicit approval", "C08": "new interpreted source",
                "C09": "independent oracle", "P03": "pre-promotion verification",
                "P06": "stable revision identity", "P07": "immutable checkpoint",
            },
        }, run_id=run_id, expected_head=_head(records))
        self.restore()
        return activated

    def cancel(self, run_id, reason="user_cancelled"):
        records = self.ledger.records()
        run = _run(records, run_id)
        if run[-1]["event"]["kind"] not in ("growth_decision", "candidate_tested"):
            raise ValueError("This run is no longer awaiting a decision.")
        if reason not in ("user_cancelled", "model_failed", "settings_changed"):
            raise ValueError("Unknown cancellation reason.")
        return self.ledger.append("candidate_cancelled", {
            "reason": reason, "approval": "denied", "resulting_revision_id": None,
            "documentation_sync": "not_required_no_change",
        }, run_id=run_id, expected_head=_head(records))

    def revert(self, revision_id):
        records = self.ledger.records()
        active = self.active_record(records)
        if active is None or active["event"]["details"]["resulting_revision_id"] != revision_id:
            raise ValueError("The active revision changed; review again.")
        record = self.ledger.append("priority_reverted", {
            "capability_id": CAPABILITY_ID, "prior_revision_id": revision_id,
            "resulting_revision_id": None, "approval": "explicit",
            "activation_event_id": active["event_id"],
            "documentation_sync": "local_reviewed_delta_repo_unpublished",
            "status_delta": f"| task.prioritize | reverted | {revision_id} | no active revision |\n",
        }, run_id=active["run_id"], expected_head=_head(records))
        self.restore()
        return record
