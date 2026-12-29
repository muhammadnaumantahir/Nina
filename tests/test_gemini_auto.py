from nina.application.gemini_auto import GeminiAutoSession
from nina.application.model_tools import ModelTools
from nina.core.settings import SettingsStore
from nina.core.settings_controller import SettingsController
from nina.platform.security.secret_store import InMemorySecretStore


def _settings():
    settings = SettingsController(SettingsStore(), InMemorySecretStore())
    settings.set("ai.providerId", "google_gemini")
    settings.saveApiKey("fixture-key")
    return settings


def _models(*names):
    return {
        "models": [
            {"name": "models/" + name, "supportedGenerationMethods": ["generateContent"]}
            for name in names
        ],
    }


def test_gemini_discovery_requires_consent_and_filters_models(qapp, monkeypatch):
    settings = _settings()
    tools = ModelTools(settings)
    calls = []
    transport = tools._gemini._transport
    monkeypatch.setattr(transport, "request", lambda *args, **kwargs: calls.append(args))
    tools.listModels()
    assert not calls and tools.hasError
    settings.set("ai.cloudApproved", True)
    tools.listModels()
    assert calls[0][0].endswith("/models?pageSize=100")
    assert "fixture-key" not in calls[0][0]
    transport.done.emit(_models("gemini-3.8-flash", "gemini-3.8-flash-tts", "gemini-3.5-pro"))
    assert tools.models == ["gemini-3.8-flash", "gemini-3.5-pro"]


def test_auto_falls_back_only_on_model_or_server_failure(qapp, monkeypatch):
    settings = _settings()
    settings.set("ai.cloudApproved", True)
    session = GeminiAutoSession(settings)
    calls, answers, errors = [], [], []
    transport = session._transport
    monkeypatch.setattr(transport, "request", lambda *args, **kwargs: calls.append(args))
    session.answered.connect(lambda answer, model: answers.append((answer, model)))
    session.failed.connect(errors.append)
    prompt = [{"role": "user", "content": "Fixture prompt"}]
    session.start(prompt)
    transport.done.emit(_models("gemini-3.8-flash", "gemini-3.1-flash-lite"))
    assert calls[-1][0].endswith("gemini-3.8-flash:generateContent")
    transport.last_http_status = 503
    transport.failed.emit("Unavailable")
    assert calls[-1][0].endswith("gemini-3.1-flash-lite:generateContent")
    transport.done.emit({"candidates": [{"content": {"parts": [{"text": "OK"}]}}]})
    assert answers == [("OK", "gemini-3.1-flash-lite")]
    session.start(prompt)
    assert calls[-1][0].endswith("gemini-3.1-flash-lite:generateContent")
    count = len(calls)
    transport.last_http_status = 429
    transport.failed.emit("Quota reached")
    assert errors == ["Quota reached"]
    assert len(calls) == count



def test_auto_tries_another_model_on_generation_timeout(qapp, monkeypatch):
    settings = _settings()
    settings.set("ai.cloudApproved", True)
    session = GeminiAutoSession(settings)
    urls = []
    transport = session._transport
    monkeypatch.setattr(transport, "request", lambda url, *args, **kwargs: urls.append(url))
    session.start([{"role": "user", "content": "Fixture prompt"}])
    transport.done.emit(_models("gemini-3.8-flash", "gemini-3.1-flash-lite"))
    transport.last_timed_out = True
    transport.failed.emit("Timed out")
    assert urls[-1].endswith("gemini-3.1-flash-lite:generateContent")
