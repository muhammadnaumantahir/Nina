import sqlite3

import pytest

from nina.sps.layers.cognitive.modules.task_planning.agenda import Agenda
from nina.sps.layers.execution.modules.action_dispatch import CapabilityUnavailable, TaskDispatcher
from nina.sps.layers.verification.modules.sandbox_validation.priority_module import PriorityModule
from nina.sps.layers.verification.modules.validation.priority_tasks import verify_priority
from nina.sps.runtime.task_research import TaskResearch

SOURCE = (
    'def priority(due, done, now):\n'
    '    return "completed" if done else "undated" if due == "" else '
    '"due" if due <= now else "scheduled"\n'
)


@pytest.mark.parametrize("source", [
    "import os\ndef priority(due, done, now): return 'due'",
    "def priority(due, done, now): return __import__('os').system('echo hi')",
    "def priority(due, done, now): return due.__class__",
    "def priority(due, done, now): return 'due'\n# private line",
    "def priority(due, done, now='due'): return 'due'",
    "def priority(due, done, now):\n    while True: pass\n    return 'due'",
    "def priority(due, done, now): return due[0]",
    "@print\ndef priority(due, done, now): return 'due'",
    "def priority(due, done, now): return 'arbitrary output'",
    "def priority(due, done, now): return " + "(" * 1000 + "'due'" + ")" * 1000,
])
def test_unsafe_python_is_not_interpreted(source):
    with pytest.raises(ValueError):
        PriorityModule(source)
    assert not verify_priority(source)["passed"]


def test_real_creation_approval_reuse_restart_and_revert(tmp_path):
    def setup():
        agenda = Agenda(tmp_path)
        dispatcher = TaskDispatcher(agenda)
        research = TaskResearch(dispatcher, tmp_path / "research")
        return agenda, dispatcher, research

    a, d, r = setup()
    try:
        for title, due in (("Undated", ""), ("Upcoming", "2099-01-01 12:00"), ("Past", "2001-01-01 12:00")):
            d.dispatch("task.create", title=title, due=due)
        before = d.dispatch("task.list")
        gap, result = r.request_priority()
        assert result is None
        candidate = r.lifecycle.propose(gap["run_id"], SOURCE, provider="ollama", model="test-double")
        assert candidate["event"]["kind"] == "candidate_tested"
        assert candidate["event"]["details"]["verification"]["passed"]
        with pytest.raises(CapabilityUnavailable):
            d.dispatch("task.prioritize")
        with pytest.raises(ValueError, match="Review"):
            r.lifecycle.approve(gap["run_id"], "wrong hash")
        approval = r.lifecycle.approve(gap["run_id"], candidate["event_hash"])
        assert len(d.registry.active()) == 10
        reuse, result = r.request_priority()
        assert [row["priority"] for row in result] == ["due", "scheduled", "undated"]
        assert reuse["event"]["details"]["observed_reuse"]
        assert before == d.dispatch("task.list")
        revision = approval["event"]["details"]["resulting_revision_id"]
        assert d.registry.resolve("task.prioritize").revision_id == revision
    finally:
        a.db.close()
    a, d, r = setup()
    try:
        assert d.registry.resolve("task.prioritize").revision_id == revision
        assert [row["priority"] for row in r.request_priority()[1]] == ["due", "scheduled", "undated"]
        r.lifecycle.revert(revision)
        assert len(d.registry.active()) == 9
        assert before == d.dispatch("task.list")
        assert r.request_priority()[1] is None
        kinds = [row["event"]["kind"] for row in r.ledger.records()]
        assert kinds.count("priority_activated") == 1
        assert kinds.count("priority_reverted") == 1
    finally:
        a.db.close()


def test_failed_and_cancelled_candidates_cannot_activate(tmp_path):
    agenda = Agenda(tmp_path)
    try:
        dispatcher = TaskDispatcher(agenda)
        research = TaskResearch(dispatcher, tmp_path / "research")
        gap, _ = research.request_priority()
        record = research.lifecycle.propose(
            gap["run_id"], "def priority(due, done, now): return 'due'",
            provider="ollama", model="test-double",
        )
        assert record["event"]["kind"] == "candidate_failed"
        assert "source" not in record["event"]["details"]
        with pytest.raises(ValueError):
            research.lifecycle.approve(gap["run_id"], record["event_hash"])
        gap, _ = research.request_priority()
        record = research.lifecycle.propose(gap["run_id"], SOURCE, provider="ollama", model="test-double")
        research.lifecycle.cancel(gap["run_id"])
        with pytest.raises(ValueError):
            research.lifecycle.approve(gap["run_id"], record["event_hash"])
        assert len(dispatcher.registry.active()) == 9
    finally:
        agenda.db.close()


def test_two_review_sessions_do_not_overwrite_active_registry(tmp_path):
    a = Agenda(tmp_path)
    try:
        d = TaskDispatcher(a)
        r1 = TaskResearch(d, tmp_path / "research")
        r2 = TaskResearch(TaskDispatcher(a), tmp_path / "research")
        g1, _ = r1.request_priority()
        g2, _ = r2.request_priority()
        c1 = r1.lifecycle.propose(g1["run_id"], SOURCE, provider="ollama", model="test-double")
        c2 = r2.lifecycle.propose(g2["run_id"], SOURCE, provider="ollama", model="test-double")
        r1.lifecycle.approve(g1["run_id"], c1["event_hash"])
        with pytest.raises(ValueError, match="registry changed"):
            r2.lifecycle.approve(g2["run_id"], c2["event_hash"])
    finally:
        a.db.close()


def test_ledger_stale_head_rejected(tmp_path):
    a = Agenda(tmp_path)
    try:
        r = TaskResearch(TaskDispatcher(a), tmp_path / "research")
        event, _ = r.request_priority()
        with pytest.raises(ValueError, match="ledger changed"):
            r.ledger.append("test", {}, expected_head="wrong")
        assert r.ledger.records() == [event]
    finally:
        a.db.close()


def test_desktop_async_generation_review_and_restart(tmp_path, qapp, monkeypatch):
    from nina.application.planner import Planner
    from nina.core.settings import SettingsStore
    from nina.core.settings_controller import SettingsController
    from nina.platform.security.secret_store import InMemorySecretStore

    settings = SettingsController(SettingsStore(None), InMemorySecretStore())
    settings.set("ai.providerId", "ollama")
    settings.set("ai.model", "test-double")
    planner = Planner(tmp_path, settings=settings)
    captured = []
    monkeypatch.setattr(planner._transport, "request", lambda *args, **kwargs: captured.append(args))
    try:
        assert planner.add("Task", "2001-01-01 00:00")
        planner.prioritize()
        assert planner.priorityResearch["canGenerate"]
        planner.generatePriority()
        assert planner.priorityResearch["busy"]
        assert captured and "Task" not in str(captured[0][2])
        planner._generated({"message": {"content": SOURCE}})
        assert planner.priorityResearch["review"]
        assert not planner.priorityResearch["active"]
        planner.approvePriority()
        assert planner.priorityResearch["active"]
        planner.prioritize()
        assert planner.tasks[0]["priority"] == "due"
    finally:
        planner.timer.stop()
        planner.store.db.close()
    new = Planner(tmp_path, settings=settings)
    try:
        assert new.priorityResearch["active"]
        new.prioritize()
        assert new.tasks[0]["priority"] == "due"
        new.revertPriority()
        assert not new.priorityResearch["active"]
        assert "priority" not in new.tasks[0]
    finally:
        new.timer.stop()
        new.store.db.close()


def test_corrupted_evidence_disables_previously_bound_generated_handler(tmp_path):
    agenda = Agenda(tmp_path)
    try:
        dispatcher = TaskDispatcher(agenda)
        research = TaskResearch(dispatcher, tmp_path / "research")
        gap, _ = research.request_priority()
        candidate = research.lifecycle.propose(gap["run_id"], SOURCE, provider="ollama", model="test-double")
        research.lifecycle.approve(gap["run_id"], candidate["event_hash"])
        assert dispatcher.registry.resolve("task.prioritize")
        with sqlite3.connect(research.ledger.path) as db:
            db.execute("DROP TRIGGER event_no_update")
            db.execute("UPDATE events SET body='{}' WHERE sequence=1")
        with pytest.raises(ValueError, match="integrity"):
            research.request_priority()
        assert dispatcher.registry.resolve("task.prioritize") is None
        with pytest.raises(CapabilityUnavailable):
            dispatcher.dispatch("task.prioritize")
    finally:
        agenda.db.close()
