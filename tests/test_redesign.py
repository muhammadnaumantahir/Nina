"""Sidebar navigation, chat attachments and the Nina Core walkthrough."""

from datetime import date, timedelta

import shiboken6
from PySide6.QtCore import QObject, Qt, QUrl
from PySide6.QtGui import QPainter, QPdfWriter
from PySide6.QtTest import QTest

import nina.app as app
from nina.application import attachment
from nina.application.attachment import Attachment
from nina.application.research_dashboard import ResearchDashboard
from nina.application.story import build_capabilities, build_days
from nina.core.controller import AssistantController
from nina.core.conversations import ConversationsController
from nina.core.demo import DemoRecognizer, DemoSynthesizer
from nina.core.settings import SettingsStore
from nina.core.settings_controller import SettingsController
from nina.core.store import ConversationStore
from nina.interfaces.desktop.views.code_graph import CodeGraphViewModel
from nina.platform.security.secret_store import InMemorySecretStore
from tests.test_controller import wait_for
from tests.test_research_dashboard import build_evidence


def test_story_reports_only_recorded_changes(tmp_path, qapp):
    dashboard = ResearchDashboard(tmp_path, CodeGraphViewModel(app.PKG))
    dashboard.refresh()
    assert dashboard.days == []
    assert dashboard.abilities["active"] == 9 and not dashboard.abilities["recorded"]
    build_evidence(tmp_path)
    dashboard.refresh()
    today = dashboard.days[0]
    assert today["headline"] == "Priority skill added"
    change = today["changes"][0]
    assert change["title"] == "Task priority added (v1)"
    assert change["tests"] and all(row["passed"] for row in change["tests"])
    abilities = dashboard.abilities
    assert (abilities["baseline"], abilities["generated"], abilities["active"]) == (9, 1, 10)
    assert abilities["rows"][-1]["since"] == "Added Day 0"
    later = build_days(dashboard._baseline, dashboard._records, date.today() + timedelta(days=2))
    assert [d["headline"] for d in later] == ["No change", "No change", "Priority skill added"]
    assert later[0]["label"] == "Day 2 · Today"
    distant = date.today() + timedelta(days=90)
    long_gap = build_days(dashboard._baseline, dashboard._records, distant)
    assert [d["number"] for d in long_gap] == [90, 0]
    assert build_capabilities(None, [], [], [])["rows"] == []


def test_attachment_reads_text_and_pdf_and_refuses_others(tmp_path, qapp, monkeypatch):
    item = Attachment()
    notes = tmp_path / "notes.md"
    notes.write_text("Chapter three", encoding="utf-8")
    item.load(QUrl.fromLocalFile(str(notes)))
    assert (item.name, item.text, item.error) == ("notes.md", "Chapter three", "")
    monkeypatch.setattr(attachment, "LIMIT", 5)
    item.load(QUrl.fromLocalFile(str(notes)))
    assert item.text == "Chapt" and "only the first" in item.note
    monkeypatch.undo()
    path = tmp_path / "two.pdf"
    writer = QPdfWriter(str(path))
    painter = QPainter(writer)
    painter.drawText(200, 300, "First")
    writer.newPage()
    painter.drawText(200, 300, "Second")
    painter.end()
    del writer
    item.load(QUrl.fromLocalFile(str(path)))
    assert "Second" in item.text and item.note == "2 page(s)"
    item.load(QUrl.fromLocalFile(str(tmp_path / "photo.png")))
    assert not item.name and not item.text and "Attach a PDF or text file" in item.error


def test_sidebar_core_walkthrough_and_sending_a_file(tmp_path, qapp):
    from nina.core.interfaces import AIProvider

    class Echo(AIProvider):
        requests = []

        def request(self, text):
            self.requests.append(text)
            self.reply.emit("Summary ready.")

        def cancel(self):
            pass

    conv = ConversationsController(ConversationStore(":memory:"))
    settings = SettingsController(SettingsStore(None), InMemorySecretStore())
    settings.set("general.onboardingDone", True)
    provider = Echo()
    controller = AssistantController(
        DemoRecognizer(), provider, DemoSynthesizer(), init_delay_ms=5, recorder=conv,
    )
    engine = app.create_engine(qapp, controller, conv, settings)
    try:
        win = engine.rootObjects()[0]
        assert wait_for(lambda: controller.state == "idle")

        def press(name):
            item = win.findChild(QObject, name)
            QTest.mouseClick(win, Qt.MouseButton.LeftButton,
                             pos=item.mapToScene(item.boundingRect().center()).toPoint())
            wait_for(lambda: False, 120)

        notes = tmp_path / "chapter3.txt"
        notes.write_text("Secret chapter body", encoding="utf-8")
        files = engine.rootContext().contextProperty("Attachment")
        files.load(QUrl.fromLocalFile(str(notes)))
        wait_for(lambda: False, 120)
        press("homeSend")
        assert wait_for(lambda: conv.messageCount == 2)
        assert "Secret chapter body" in provider.requests[-1]
        assert conv.model_context()[0]["content"] == "chapter3.txt\nSummarize this file."
        assert not files.name

        sidebar = win.findChild(QObject, "sidebar")
        conv.newConversation()
        assert conv.currentId == -1
        win.setProperty("page", "core")
        wait_for(lambda: False, 120)
        assert not sidebar.property("visible")
        screen = win.findChild(QObject, "ninaCoreScreen")
        press("coreNext")
        assert screen.property("tab") == 1
        press("coreNext")
        assert screen.property("tab") == 2
        press("coreBack")
        assert win.property("page") == "home" and sidebar.property("visible")
        press("sidebarNewChat")
        assert conv.currentId == -1
    finally:
        shiboken6.delete(engine)
