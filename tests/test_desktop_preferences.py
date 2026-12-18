import sys

import pytest
from PySide6.QtCore import QUrl

from nina.application.desktop_chat import DesktopChatProvider
from nina.core.settings import SettingsStore
from nina.core.settings_controller import SettingsController
from nina.integrations.speech.local_desktop import speech_files
from nina.platform.security.secret_store import InMemorySecretStore


@pytest.fixture
def chat(qapp, monkeypatch):
    settings = SettingsController(SettingsStore(), InMemorySecretStore())
    settings.set("ai.providerId", "ollama")
    settings.set("ai.model", "primary")
    settings.set("ai.localPreference", "Use compact lists")
    provider = DesktopChatProvider(settings)
    calls = []
    monkeypatch.setattr(provider._transport, "request", lambda *args: calls.append(args))
    return settings, provider, calls


@pytest.mark.parametrize("failure", ["network", "empty"])
def test_backup_once_on_same_local_server(chat, failure):
    settings, provider, calls = chat
    settings.set("ai.localBackup", "small")
    errors = []
    provider.failed.connect(errors.append)
    provider.request("hello")
    if failure == "network":
        provider._transport.failed.emit("offline")
    else:
        provider._transport.done.emit({})
    provider._transport.failed.emit("failed again")
    assert errors == ["failed again"]
    assert [item[2]["model"] for item in calls] == ["primary", "small"]
    assert calls[0][:2] == calls[1][:2] == ("http://127.0.0.1:11434/api/chat", {})
    assert calls[0][2]["messages"] == calls[1][2]["messages"]
    assert "Use compact lists" in calls[1][2]["messages"][0]["content"]


@pytest.mark.parametrize("backup", ["", "primary"])
def test_no_duplicate_attempt(chat, backup):
    settings, provider, calls = chat
    settings.set("ai.localBackup", backup)
    provider.request("hello")
    provider._transport.failed.emit("offline")
    assert len(calls) == 1


def test_cancel_clears_backup(chat):
    settings, provider, calls = chat
    settings.set("ai.localBackup", "small")
    provider.request("hello")
    provider.cancel()
    provider._transport.failed.emit("late")
    assert len(calls) == 1


def test_cloud_omits_local_preferences_and_never_retries(chat):
    settings, provider, calls = chat
    settings.set("ai.localBackup", "small")
    settings.set("ai.providerId", "openai")
    settings.set("ai.model", "example")
    settings.saveApiKey("test-only-credential")
    provider.request("hello")
    assert not calls
    settings.set("ai.cloudApproved", True)
    provider.request("hello")
    provider._transport.failed.emit("offline")
    assert len(calls) == 1
    assert "Use compact lists" not in str(calls)
    assert "You are Nina" in str(calls)


def test_voice_selection_persists_and_clear_restores_environment(qapp, tmp_path, monkeypatch):
    path = tmp_path / "settings.json"
    settings = SettingsController(SettingsStore(path), InMemorySecretStore())
    model = tmp_path / "speech model.bin"
    url = QUrl.fromLocalFile(str(model))
    assert not settings.selectSpeechModel(QUrl("https://example.org/model.bin"))
    assert not settings.selectSpeechModel(url)
    model.touch()
    assert not settings.selectSpeechModel(url)
    model.write_bytes(b"fixture")
    assert settings.selectSpeechModel(url)
    assert settings.startupSpeechModel == ""
    saved = SettingsStore(path).get("voice.whisperModel")
    assert saved == str(model)
    monkeypatch.setenv("NINA_WHISPER_MODEL", str(tmp_path / "missing.bin"))
    monkeypatch.setenv("NINA_WHISPER_EXECUTABLE", sys.executable)
    assert speech_files(saved)[1] == model.resolve()
    assert settings.set("voice.whisperModel", "")
    assert speech_files(SettingsStore(path).get("voice.whisperModel")) is None
