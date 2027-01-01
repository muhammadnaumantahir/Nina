import shiboken6
from PySide6.QtCore import QObject, Qt
from PySide6.QtTest import QTest

from nina.app import build_settings, create_engine
from nina.core.conversations import ConversationsController
from nina.core.store import ConversationStore
from nina.platform.security.secret_store import InMemorySecretStore


def test_desktop_navigation(qapp, tmp_path, monkeypatch):
    monkeypatch.setattr("nina.app.default_db_path", lambda: tmp_path / "test.db")
    settings = build_settings(secrets=InMemorySecretStore())
    settings.set("general.onboardingDone", True)
    settings.set("general.reduceMotion", True)
    chats = ConversationsController(ConversationStore(":memory:"))
    engine = create_engine(qapp, conversations=chats, settings=settings)
    try:
        win = engine.rootObjects()[0]
        win.resize(960, 640)
        loader = win.findChild(QObject, "pageLoader")
        sidebar = win.findChild(QObject, "sidebar")
        def navigate(label):
            button = next(c for c in sidebar.findChildren(QObject) if c.property("label")==label)
            QTest.mouseClick(win, Qt.LeftButton, pos=button.mapToScene(button.boundingRect().center()).toPoint())
            QTest.qWait(60)
        QTest.qWait(100)
        win.setProperty("chatDraft","keep me")
        navigate("Voice")
        assert loader.property("item").objectName()=="voiceScreen"
        assert engine.rootContext().contextProperty("Assistant").state != "listening"
        assert all(c.property("label") != "Tools" for c in sidebar.findChildren(QObject))
        navigate("Nina Core")
        loader.property("item").workspace.emit()
        assert loader.property("item").property("initialTab")=="developer"
        assert win.property("chatDraft")=="keep me"
        win.setProperty("page","core")
        core=loader.property("item")
        core.setProperty("tab",3)
        assert core.findChild(QObject,"skillReview").isVisible()
        win.setProperty("page","home")
        win.requestActivate()
        QTest.qWait(100)
        engine.desktop.route("analyze performance")
        assert engine.desktop.view["pending"]
        QTest.qWait(50)
        popup=win.findChild(QObject,"actionReview")
        assert popup.property("visible")
        QTest.keyClick(win, Qt.Key_Escape)
        QTest.qWait(50)
        assert not popup.property("visible")
        assert not engine.desktop.view["pending"]
    finally:
        shiboken6.delete(engine)
