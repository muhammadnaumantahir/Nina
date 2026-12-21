import json

import pytest

from nina.sps.layers.cognitive.modules.task_planning.agenda import Agenda
from nina.sps.layers.execution.modules.action_dispatch import TaskDispatcher
from nina.sps.layers.knowledge.modules.code_knowledge_graph.queries.revision_diff import (
    compare_snapshots, source_diff,
)
from nina.sps.layers.knowledge.modules.code_knowledge_graph.storage.revisions import materialize
from nina.sps.layers.knowledge.modules.validation_knowledge import status_sync
from nina.sps.runtime.task_research import TaskResearch
from tests.test_priority_lifecycle import SOURCE
from tests.test_priority_learning import V2_SOURCE


def setup(tmp_path):
    agenda = Agenda(tmp_path)
    dispatcher = TaskDispatcher(agenda)
    return agenda, dispatcher, TaskResearch(dispatcher, tmp_path / "research")


def propose(research):
    event, _ = research.request_priority()
    candidate = research.lifecycle.propose(event["run_id"], SOURCE, provider="ollama", model="test-double")
    return event, candidate


def test_real_candidate_and_active_graph_and_exact_status_patch(tmp_path):
    agenda, dispatcher, research = setup(tmp_path)
    try:
        event, candidate = propose(research)
        details = candidate["event"]["details"]
        baseline = research.baseline.read()
        before = materialize(baseline, details["before_snapshot"])
        tested = materialize(baseline, details["candidate_snapshot"])
        change = compare_snapshots(before, tested)
        assert change["files"]["generated/task_priority.py"] == "added"
        assert change["modules"]["nina.generated.task_priority"] == "added"
        assert change["symbols"]["nina.generated.task_priority:priority"] == "added"
        assert set(change["files"].values()) == {"added", "unchanged"}
        assert set(change["components"].values()) == {"unchanged"}
        assert "+def priority" in source_diff(before, tested, "generated/task_priority.py")
        assert tested["registry"][-1]["lifecycle"] == "tested"
        assert len(dispatcher.registry.active()) == 9
        patch = details["status_patch"]
        assert patch["patch"].startswith("--- before/docs/STATUS.md")
        assert details["intended_active_snapshot_id"] in patch["patch"]
        active = research.lifecycle.approve(event["run_id"], candidate["event_hash"])
        active_details = active["event"]["details"]
        assert active_details["status_patch"] == patch
        snapshot = materialize(baseline, active_details["active_snapshot"])
        assert snapshot["snapshot_id"] == details["intended_active_snapshot_id"]
        assert snapshot["registry"][-1]["lifecycle"] == "active"
        assert snapshot["source"]["generated/task_priority.py"]["text"] == SOURCE
        assert len(dispatcher.registry.active()) == 10
        preview = research.lifecycle.preview_revert(snapshot["registry"][-1]["revision_id"])
        record = research.lifecycle.revert(snapshot["registry"][-1]["revision_id"], preview)
        reverted = materialize(baseline, record["event"]["details"]["active_snapshot"])
        assert "generated/task_priority.py" not in reverted["source"]
        assert compare_snapshots(snapshot, reverted)["files"]["generated/task_priority.py"] == "removed"
        assert len(dispatcher.registry.active()) == 9
    finally:
        agenda.db.close()


def test_stale_document_patch_blocks_promotion_without_registry_change(tmp_path, monkeypatch):
    agenda, dispatcher, research = setup(tmp_path)
    try:
        monkeypatch.setattr(status_sync, "_base", lambda: ("## Maintenance log\nA\n", "docs/STATUS.md"))
        event, candidate = propose(research)
        monkeypatch.setattr(status_sync, "_base", lambda: ("## Maintenance log\nB\n", "docs/STATUS.md"))
        with pytest.raises(ValueError, match="STATUS changed"):
            research.lifecycle.approve(event["run_id"], candidate["event_hash"])
        assert len(dispatcher.registry.active()) == 9
        assert research.ledger.records()[-1]["event"]["kind"] == "promotion_blocked"
    finally:
        agenda.db.close()


def test_snapshot_integrity_and_legacy_source_not_fabricated(tmp_path):
    agenda, _, research = setup(tmp_path)
    try:
        _, candidate = propose(research)
        snapshot = candidate["event"]["details"]["candidate_snapshot"]
        snapshot["stage"] = "active"
        with pytest.raises(ValueError, match="integrity"):
            materialize(research.baseline.read(), snapshot)
    finally:
        agenda.db.close()
