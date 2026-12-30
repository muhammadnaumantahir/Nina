from PySide6.QtCore import QObject, QtMsgType, qInstallMessageHandler

from nina.app import create_engine
from nina.application.desktop_chat import DesktopChatProvider
from nina.application.nina_core import NinaCore
from nina.core.conversations import ConversationsController
from nina.core.settings import SettingsStore
from nina.core.settings_controller import SettingsController
from nina.core.store import ConversationStore
from nina.platform.security.secret_store import InMemorySecretStore
from nina.sps.layers.knowledge.modules.context_retrieval.personal_memory import store
from tests.test_controller import wait_for


def fact(**overrides):
    return dict(
        dict(
            kind="project",
            subject="Atlas",
            relation="uses",
            value="Python",
            confidence=95,
            importance=4,
        ),
        **overrides,
    )


def test_memory_persistence_expiry_edit_forget_and_style(qapp, tmp_path, monkeypatch):
    clock = [1000]
    monkeypatch.setattr(store, "utc_now", lambda: clock[0])
    core = NinaCore(tmp_path)
    assert not core.save(fact())
    assert core.save(fact())
    assert not core.save(fact(kind="working"))
    assert not core.save(fact(kind="short"))
    assert core.approveStyle("Teaching")
    assert not core.approveStyle("bad")
    assert len(core.facts) == 3
    core.store.db.close()
    reopened = NinaCore(tmp_path)
    assert reopened.style == "Teaching"
    assert reopened.approveStyle("Balanced")
    assert len(reopened.revisions) == 3
    assert len(reopened.facts) == 2
    clock[0] += 86401
    assert reopened.find("Atlas") == ["Atlas uses Python"]
    row = reopened.facts[0]
    assert row["last_used"] == clock[0]
    assert not reopened.save(fact(id=row["id"], value="Dart"))
    assert reopened.find("Atlas") == ["Atlas uses Dart"]
    reopened.forget("project", row["id"])
    assert not reopened.find("Atlas")


def test_local_only_recall_and_ranking(qapp, monkeypatch):
    settings = SettingsController(SettingsStore(), InMemorySecretStore())
    core = settings.nina_core
    core.save(fact())
    chat = DesktopChatProvider(settings)
    calls = []
    monkeypatch.setattr(chat._transport, "request", lambda *args, **kwargs: calls.append(args[2]))
    for provider in ("ollama", "groq"):
        settings.set("ai.providerId", provider)
        settings.set("ai.model", "test")
        if provider == "groq":
            settings.saveApiKey("fixture")
            settings.set("ai.cloudApproved", True)
        chat.request("What does Atlas use?")
        assert ("Atlas uses Python" in calls[-1]["messages"][0]["content"]) == (
            provider == "ollama"
        )
    routes = [("groq", "a"), ("zai", "b")]
    core.record(routes[1], "coding", 500, "reply")
    assert core.rank(routes, "coding")[0] == routes[1]
    assert core.rank(routes, "chat") == routes
    core.rate(core.events[0]["id"], -1)
    assert core.rank(routes, "coding") == routes


def test_render_core_tabs(qapp):
    import shiboken6

    problems = []

    def capture(mode, ctx, msg):
        if mode in (QtMsgType.QtWarningMsg, QtMsgType.QtCriticalMsg) and "qml" in msg.lower():
            problems.append(msg)

    old = qInstallMessageHandler(capture)
    try:
        settings = SettingsController(SettingsStore(), InMemorySecretStore())
        settings.set("general.onboardingDone", True)
        settings.nina_core.save(fact())
        settings.nina_core.record(("groq", "a"), "coding", 500, "reply")
        conversations = ConversationsController(ConversationStore(":memory:"))
        engine = create_engine(qapp, conversations=conversations, settings=settings)
        win = engine.rootObjects()[0]
        win.setProperty("page", "memory")
        wait_for(lambda: False, 100)
        page = win.findChild(QObject, "pageLoader").property("item")
        for tab in ("Memory", "Graph", "DNA", "Brain", "Skills", "Evolution"):
            assert page.setProperty("tab", tab)
            wait_for(lambda: False, 80)
            assert not win.grabWindow().isNull()
        win.setProperty("settingsTab", "ai")
        win.setProperty("page", "settings")
        wait_for(lambda: False, 120)
        assert not win.grabWindow().isNull()
        shiboken6.delete(engine)
    finally:
        qInstallMessageHandler(old)
    assert not problems, problems


def test_skill_statistics_and_manual_model_routing(qapp, tmp_path, monkeypatch):
    from nina.application.cloud_auto import CloudAutoSession
    from nina.application.planner import Planner

    settings = SettingsController(SettingsStore(), InMemorySecretStore(), str(tmp_path))
    core = settings.nina_core
    planner = Planner(str(tmp_path))
    core.attach_planner(planner)
    assert planner.add("Review a draft", "")
    assert not planner.add("Review a draft", "")
    create = next(row for row in core.skills if row["capability_id"] == "task.create")
    assert (create["successes"], create["failures"]) == (1, 1)
    hub = settings.hub
    assert hub.addKey("groq", "fixture", "Test")
    hub.setInChat(True)
    hub.setStrategy("manual")
    routes = hub.routes()
    assert len(routes) > 1
    core.record(routes[-1], "chat", 20, "reply")
    session = CloudAutoSession(settings)
    calls = []
    monkeypatch.setattr(session._transport, "request", lambda *a, **kw: calls.append(a))
    session.start([{"role": "user", "content": "hello"}])
    assert calls[-1][2]["model"] == routes[0][1]
    session._transport.done.emit({"choices": [{"message": {"content": "OK"}}]})
    assert core.performance[0]["replies"] == 1
    for provider, model in routes:
        hub.setModelOn(provider + "|" + model, False)
    session.start([{"role": "user", "content": "hello"}])
    assert len(calls) == 1


def test_memory_review_flags_duplicate_and_stale_entries(qapp, monkeypatch):
    clock = [10000]
    monkeypatch.setattr(store, "utc_now", lambda: clock[0])
    core = NinaCore()
    assert not core.save(fact())
    assert not core.save(fact(subject="atlas", kind="personal"))
    assert len(core.find("Atlas")) == 1
    assert sum(bool(row["review"]) for row in core.facts) == 1
    clock[0] += 91 * 86400
    core.refresh()
    assert all(row["review"] for row in core.facts)


def test_extract_needs_confirmation_and_advice_tracks_recovery(qapp):
    core = NinaCore()
    draft = core.draft("Atlas uses Python.")
    assert draft == dict(subject="Atlas", relation="uses", value="Python")
    assert core.draft("Atlas Python use karti hai") == draft
    assert not core.draft("Who uses Python?")
    assert not core.facts
    route = ("groq", "a")
    for _ in range(2):
        core.record(route, "coding", 50, "429")
    assert "quota" in core.performance[0]["advice"]
    core.record(route, "coding", 400, "reply")
    assert not core.performance[0]["advice"]
