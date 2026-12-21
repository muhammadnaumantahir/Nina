from pathlib import Path

from PySide6.QtCore import QObject, QtMsgType, qInstallMessageHandler

from nina.application.research_dashboard import ResearchDashboard
from nina.interfaces.desktop.views.code_graph import CodeGraphViewModel
from nina.sps.layers.cognitive.modules.task_planning.agenda import Agenda
from nina.sps.layers.execution.modules.action_dispatch import TaskDispatcher
from nina.sps.runtime.task_research import TaskResearch
from tests.test_controller import wait_for
from tests.test_priority_lifecycle import SOURCE


def build_evidence(folder):
    agenda = Agenda(folder)
    try:
        research = TaskResearch(TaskDispatcher(agenda), folder / "research")
        gap, _ = research.request_priority()
        proposed = research.lifecycle.propose(gap["run_id"], SOURCE, provider="ollama", model="test-double")
        active = research.lifecycle.approve(gap["run_id"], proposed["event_hash"])
        research.request_priority()
        return proposed, active
    finally:
        agenda.db.close()


def test_real_dashboard_projections_and_graph(tmp_path, qapp):
    graph = CodeGraphViewModel(Path(__file__).resolve().parents[1] / "src/nina")
    dashboard = ResearchDashboard(tmp_path, graph)
    dashboard.refresh()
    assert dashboard.activeCount == -1 and not dashboard.timeline
    proposed, active = build_evidence(tmp_path)
    dashboard.refresh()
    assert dashboard.activeCount == 10
    assert dashboard.timeline[0]["kind"] == "Day 0 baseline"
    assert dashboard.capabilities("prioritize", "generated", "active", "create", "1")[0]["event_id"] == active["event_id"]
    dashboard.selectEvent(proposed["event_id"])
    assert dashboard.detail["why"]
    assert dashboard.comparison["counts"]["modules"]["added"] == 1
    dashboard.graphSide("before")
    assert "nina.generated.task_priority" not in graph.modules
    dashboard.graphSide("after")
    assert "nina.generated.task_priority" in graph.modules
    assert graph.moduleStatuses["nina.generated.task_priority"] == "added"
    dashboard.inspectSource("generated/task_priority.py")
    assert "+def priority" in dashboard.sourceDiff
    dashboard.graphSide("live")
    assert not graph.revisionLabel


def test_qml_renders_four_locked_destinations(tmp_path, qapp):
    import shiboken6
    from nina.app import create_engine
    from nina.core.settings import SettingsStore
    from nina.core.settings_controller import SettingsController
    from nina.core.conversations import ConversationsController
    from nina.core.store import ConversationStore
    from nina.platform.security.secret_store import InMemorySecretStore

    _, active = build_evidence(tmp_path)
    settings = SettingsController(SettingsStore(None), InMemorySecretStore(), data_folder=str(tmp_path))
    settings.set("general.onboardingDone", True)
    problems = []
    def handler(mode, context, msg):
        if mode in (QtMsgType.QtWarningMsg, QtMsgType.QtCriticalMsg, QtMsgType.QtFatalMsg) and not any(
            name in msg.lower() for name in ("pulse", "pipewire", "multimedia")
        ):
            problems.append(msg)
    old = qInstallMessageHandler(handler)
    try:
        engine = create_engine(qapp, conversations=ConversationsController(ConversationStore(":memory:")), settings=settings)
        assert engine.rootObjects()
        try:
            win = engine.rootObjects()[0]
            win.setProperty("page", "spsResearch")
            assert wait_for(lambda: win.findChild(QObject, "spsResearchDashboard") is not None)
            item = win.findChild(QObject, "spsResearchDashboard")
            model = engine.rootContext().contextProperty("SPSResearch")
            model.selectEvent(active["event_id"])
            for destination in ("journey", "capabilities", "graph", "experiments"):
                if destination == "graph":
                    model.graphSide("after")
                item.setProperty("destination", destination)
                wait_for(lambda: False, 120)
                assert not win.grabWindow().isNull()
        finally:
            shiboken6.delete(engine)
    finally:
        qInstallMessageHandler(old)
    assert problems == []
