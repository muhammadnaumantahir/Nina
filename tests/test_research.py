import pytest
from PySide6.QtCore import QUrl

from nina.application.research import Research
from nina.core.settings import SettingsStore
from nina.core.settings_controller import SettingsController
from nina.platform.security.secret_store import InMemorySecretStore
from nina.sps.layers.evolution.modules.self_programming.proposals import validate
from nina.sps.layers.knowledge.modules.project_knowledge.index import Index


@pytest.fixture
def research(qapp, tmp_path, monkeypatch):
    settings = SettingsController(SettingsStore(), InMemorySecretStore(), str(tmp_path))
    settings.set("ai.providerId", "ollama")
    settings.set("ai.model", "tiny")
    r = Research(settings)
    r.calls = []
    monkeypatch.setattr(r.transport, "request", lambda *args, **kwargs: r.calls.append(args))
    return r


def test_urdu_memory_and_passages_filter_unspecific_matches(tmp_path):
    from nina.sps.layers.knowledge.modules.context_retrieval.personal_memory.recall import recall

    notes = "میرا شہر لاہور ہے\nمیرا شہر لاہور ہے\nمیرا نام علی ہے"
    assert recall(notes, "میرا شہر کیا ہے؟") == ["میرا شہر لاہور ہے"]
    path = tmp_path / "notes.md"
    path.write_text("میرا نام علی ہے\n" + "x" * 900 + "\nشہر لاہور ہے", encoding="utf8")
    index = Index(tmp_path)
    index.add(path)
    matches = index.search("شہر کیا ہے؟")
    assert len(matches) == 1 and "لاہور" in matches[0]
    index.db.close()


def test_refresh_and_delete(research, tmp_path):
    path = tmp_path / "notes.md"
    path.write_text("one\n" + "x" * 900 + "\nYour code is Python")
    research.add(QUrl.fromLocalFile(str(path)))
    research.search("Python", False)
    assert "line 3" in research.output and "notes.md" in research.output
    assert Index(tmp_path).search("Python")
    path.write_text("Nina is local")
    research.update(str(path), False)
    assert not research.index.search("Python")
    research.search("Nina", True)
    assert "Nina is local" in str(research.calls[0])
    research.transport.done.emit({"message": {"content": "Local [1]"}})
    assert "Retrieved passages" in research.output
    research.update(str(path), True)
    assert path.exists() and not Index(tmp_path).sources()


def test_cloud_guard(research, tmp_path):
    path = tmp_path / "notes.txt"
    path.write_text("private material")
    research.add(QUrl.fromLocalFile(str(path)))
    research.settings.set("ai.providerId", "openai")
    research.search("private", True)
    research.propose("a=2", "change")
    assert not research.calls


def test_reviewed_proposal(research):
    staged = []
    research.staged.connect(staged.append)
    for current in ["x=3", "x=1"]:
        research.propose("x=1", "increase")
        research.transport.done.emit({"message": {"content": "x=2"}})
        assert research.state["ready"] and "Why" in research.output
        research.stage(current)
    assert staged == ["x=2"]


def test_reject_removed_definitions():
    with pytest.raises(ValueError):
        validate("def hello(): pass", "x=1")
    with pytest.raises(SyntaxError):
        validate("x=1", "if:")


def test_federated_opt_in_and_private_body(research, tmp_path, monkeypatch):
    calls = []
    monkeypatch.setattr(research.web, "request", lambda *args, **kwargs: calls.append(args))
    path = tmp_path / "secret-file.md"
    path.write_text("private fact about wake phrase")
    research.add(QUrl.fromLocalFile(str(path)))
    research.retrieve("wake phrase", False, True, False)
    assert not calls and "Code Graph" in research.output and "private fact" in research.output
    research.retrieve("wake phrase", True, True, True)
    assert "private" not in str(calls) and "secret-file" not in str(calls)
    assert calls[0][0].startswith("https://en.wikipedia.org/w/api.php?")
    research.web.done.emit(
        {"query": {"pages": [{"title": "Voice", "pageid": 12, "extract": "Sample excerpt"}]}}
    )
    assert "[3] Wikipedia" in research.references
    assert "curid=12" in str(research.calls)
    research.transport.done.emit({"message": {"content": "Answer [1]"}})
    assert "Code Graph" in research.output
    research.retrieve("wake phrase", False, True, True)
    research.web.failed.emit("Offline")
    assert "unavailable" in research.output and "private fact" in research.output


def test_cancel_web_does_not_send_to_model(research):
    from unittest.mock import patch

    with patch.object(research.web, "request"):
        research.retrieve("Nina", True, False, True)
        research.clear()
        research.web.done.emit(
            {"query": {"pages": [{"title": "Test", "pageid": 4, "extract": "late"}]}}
        )
        assert not research.calls and not research.output


def test_pdf_page_sources(research, tmp_path):
    from PySide6.QtGui import QPainter, QPdfWriter

    path = tmp_path / "book.pdf"
    writer = QPdfWriter(str(path))
    painter = QPainter(writer)
    painter.drawText(100, 200, "First section apples")
    writer.newPage()
    painter.drawText(100, 200, "Second section oranges")
    painter.end()
    del painter, writer
    research.add(QUrl.fromLocalFile(str(path)))
    research.search("oranges", False)
    assert "page 2" in research.output and "oranges" in research.output


def test_citation_warnings(research, tmp_path):
    path = tmp_path / "notes.txt"
    path.write_text("Evidence about Nina")
    research.add(QUrl.fromLocalFile(str(path)))
    for answer in ("Answer [9]", "Uncited answer"):
        research.search("Nina", True)
        research.transport.done.emit({"message": {"content": answer}})
        assert "Citation warning" in research.output
    research.search("Nina", True)
    research.transport.done.emit({"message": {"content": "Answer [1]"}})
    assert "Citation warning" not in research.output
