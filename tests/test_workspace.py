import pytest
import shiboken6
from PySide6.QtCore import QObject, QUrl
from PySide6.QtGui import QImage

from nina.app import create_engine
from nina.application.workspace import Workspace
from nina.core.conversations import ConversationsController
from nina.core.settings import SettingsStore
from nina.core.settings_controller import SettingsController
from nina.core.store import ConversationStore
from nina.platform.security.secret_store import InMemorySecretStore
from tests.test_controller import wait_for


@pytest.fixture
def workspace(qapp):
    prefs = SettingsController(SettingsStore(), InMemorySecretStore())
    prefs.set("general.onboardingDone", True)
    return Workspace(prefs)


def test_preview_is_explicit_local_only(workspace, tmp_path, monkeypatch):
    calls = []
    monkeypatch.setattr(workspace.transport, "request", lambda *args: calls.append(args))
    doc = tmp_path / "notes.txt"
    doc.write_text("sensitive")
    workspace.load(QUrl.fromLocalFile(str(doc)))
    workspace.analyze("read")
    assert not calls
    workspace.settings.set("ai.providerId", "ollama")
    workspace.settings.set("ai.model", "tiny")
    workspace.load(QUrl.fromLocalFile(str(doc)))
    assert not calls and workspace.view["text"] == "sensitive"
    workspace.analyze("read")
    assert len(calls) == 1 and calls[0][0].startswith("http://127.0.0.1:")
    workspace.transport.done.emit({"message": {"content": "answer"}})
    assert workspace.output == "answer"
    workspace.settings.set("ai.providerId", "openai")
    assert not workspace.output and not workspace.text


def test_image_and_cancel(workspace, tmp_path):
    image = QImage(20, 30, QImage.Format_RGB32)
    image.fill(0)
    path = tmp_path / "a.png"
    assert image.save(str(path))
    workspace.load(QUrl.fromLocalFile(str(path)))
    assert workspace.view["image"].startswith("data:image/jpeg;base64,")
    workspace.scheduleCapture()
    assert workspace.capture_timer.isActive()
    workspace.clear()
    assert not workspace.capture_timer.isActive() and not workspace.image


def test_single_approval(workspace, monkeypatch, tmp_path):
    calls = []
    monkeypatch.setattr(
        "nina.application.workspace.execute", lambda item: calls.append(item) or True
    )
    for url in ["file:///tmp/a", "javascript:alert(1)", "https://user:pass@example.org"]:
        workspace.prepare("Website", url)
        workspace.approve(True)
    workspace.prepare("Website", "https://example.org")
    workspace.approve(False)
    assert not calls
    workspace.prepare("Folder", QUrl.fromLocalFile(str(tmp_path)).toString())
    workspace.approve(True)
    workspace.approve(True)
    assert len(calls) == 1 and calls[0].target == str(tmp_path.resolve())


def test_tools_navigation(qapp, workspace):
    engine = create_engine(
        qapp,
        conversations=ConversationsController(ConversationStore(":memory:"), qapp),
        settings=workspace.settings,
    )
    try:
        win = engine.rootObjects()[0]
        win.setProperty("page", "tools")
        assert wait_for(lambda: win.findChild(QObject, "toolsScreen") is not None)
        assert not win.grabWindow().isNull()
        win.setProperty("page", "graph")
        assert wait_for(lambda: win.findChild(QObject, "componentTree") is not None)
        assert win.findChild(QObject, "componentTree").property("count") == 10
    finally:
        shiboken6.delete(engine)
