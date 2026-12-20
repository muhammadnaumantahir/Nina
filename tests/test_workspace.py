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


def test_input_review_expires_without_sending(workspace, monkeypatch):
    workspace.targets = {123: (1001, "Fixture")}
    workspace.reviewInput("123", "Home", 0, 0)
    assert workspace.input_expiry.isActive() and workspace.pending
    monkeypatch.setattr("nina.application.workspace.Input.apply", lambda self: pytest.fail())
    workspace.expire_input()
    workspace.approve(True)
    assert not workspace.pending and "expired" in workspace.status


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
        diagram = win.findChild(QObject, "componentMap")
        graph = engine.rootContext().contextProperty("CodeGraph")
        tree = win.findChild(QObject, "componentTree")
        path = graph.branches("wake_phrase", [])
        count = 10
        for row in path:
            diagram.navigate.emit(row["name"])
            count += len(row["children"])
            assert tree.property("count") == count
            assert graph.details["name"] == row["name"]
        assert "wake_request" in graph.details["symbols"]
        diagram.navigate.emit(path[0]["name"])
        assert tree.property("count") == 10
        diagram.navigate.emit("")
        assert tree.property("count") == 10
    finally:
        shiboken6.delete(engine)


def test_pdf_page_crop_and_analysis(workspace, tmp_path, monkeypatch):
    from PySide6.QtGui import QPainter, QPdfWriter

    path = tmp_path / "two.pdf"
    writer = QPdfWriter(str(path))
    painter = QPainter(writer)
    painter.drawText(200, 300, "First")
    writer.newPage()
    painter.drawText(200, 300, "Second")
    painter.end()
    del writer
    workspace.settings.set("ai.providerId", "ollama")
    workspace.settings.set("ai.model", "vision")
    workspace.load(QUrl.fromLocalFile(str(path)))
    assert workspace.view["pages"] == 2 and "First" in workspace.text
    workspace.showPage(2)
    assert "Second" in workspace.text and "First" not in workspace.text
    calls = []
    monkeypatch.setattr(workspace.transport, "request", lambda *args: calls.append(args))
    workspace.analyze("explain")
    message = calls[-1][2]["messages"][-1]
    assert "PDF page 2" in message["content"] and "images" not in message
    workspace.transport.done.emit({"message": {"content": "summary"}})
    assert workspace.output.startswith("Page 2")
    before = workspace.image
    workspace.selectRegion(-1, 0, 1, 1)
    assert workspace.image == before
    workspace.selectRegion(0.25, 0.25, 0.5, 0.5)
    assert workspace.image != before and not workspace.text
    workspace.analyze("inspect")
    assert calls[-1][2]["messages"][-1]["images"] == [workspace.image]
    workspace.clear()
    assert not workspace.view["pages"]


@pytest.mark.parametrize("kind", ["Copy", "Rename"])
def test_file_rollback(workspace, tmp_path, kind):
    a = tmp_path / "a.txt"
    b = tmp_path / "b.txt"
    a.write_text("first")
    url = QUrl.fromLocalFile(str(a))
    workspace.reviewFile(kind, url, "../bad.txt")
    assert not workspace.pending
    workspace.reviewFile(kind, url, b.name)
    workspace.approve(False)
    assert not b.exists()
    workspace.reviewFile(kind, url, b.name)
    workspace.approve(True)
    assert b.read_text() == "first"
    workspace.reviewUndo()
    workspace.approve(True)
    assert not b.exists() and a.read_text() == "first"
    workspace.reviewFile(kind, url, b.name)
    b.write_text("other")
    workspace.approve(True)
    assert b.read_text() == "other"
    b.unlink()
    workspace.reviewFile(kind, url, b.name)
    workspace.approve(True)
    b.write_text("new contents")
    workspace.reviewUndo()
    workspace.approve(True)
    assert b.read_text() == "new contents"


def test_input_window_recheck(workspace, monkeypatch):
    workspace.targets = {10: (12, "Test")}
    monkeypatch.setattr(
        "nina.sps.layers.execution.modules.action_dispatch.desktop.input.windows",
        lambda: {10: (13, "Different")},
    )
    workspace.reviewInput("10", "Left click", 50, 30)
    assert "50, 30" in workspace.view["pending"]
    workspace.approve(True)
    assert "changed" in workspace.status
    workspace.reviewInput("10", "Invalid", 0, 0)
    assert not workspace.pending
