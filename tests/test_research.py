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
