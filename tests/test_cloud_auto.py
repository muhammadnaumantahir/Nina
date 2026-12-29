from nina.application.model_tools import ModelTools
from nina.core.settings import SettingsStore
from nina.core.settings_controller import SettingsController
from nina.platform.security.secret_store import InMemorySecretStore


def test_direct_auto_requires_consent_and_switches_provider_on_rate_limit(qapp, monkeypatch):
    settings = SettingsController(SettingsStore(), InMemorySecretStore())
    for provider, key in [("groq", "fixture-groq"), ("openrouter", "fixture-router")]:
        assert settings.set("ai.providerId", provider)
        assert settings.saveApiKey(key)
    assert settings.set("ai.providerId", "cloud_auto")
    tools = ModelTools(settings)
    calls = []
    transport = tools._auto._transport
    monkeypatch.setattr(transport, "request", lambda *args, **kwargs: calls.append(args))

    tools.testConnection()
    assert tools.hasError and not calls
    settings.set("ai.cloudApproved", True)
    tools.testConnection()
    assert calls[-1][0] == "https://api.groq.com/openai/v1/chat/completions"
    assert calls[-1][1]["Authorization"] == "Bearer fixture-groq"

    transport.last_http_status = 429
    transport.failed.emit("Rate limited")
    assert calls[-1][0] == "https://openrouter.ai/api/v1/chat/completions"
    assert calls[-1][1]["Authorization"] == "Bearer fixture-router"
    assert calls[-1][2]["model"] == "openrouter/free"
    transport.done.emit({"model": "test/model:free", "choices": [{"message": {"content": "OK"}}]})
    assert tools.message == "Connection verified with openrouter / test/model:free."


def test_auto_provider_keys_and_pause_are_managed_from_auto_route(qapp, monkeypatch):
    settings = SettingsController(SettingsStore(), InMemorySecretStore())
    assert settings.set("ai.providerId", "cloud_auto")
    assert settings.saveAutoProviderKey("groq", "fixture-groq")
    assert settings.saveAutoProviderKey("openrouter", "fixture-router")
    assert not settings.saveAutoProviderKey("custom_openai_compatible", "fixture-custom")
    assert settings.setAutoProviderEnabled("groq", False)
    assert settings.set("ai.cloudApproved", True)
    assert settings.values["ai.providerId"] == "cloud_auto"
    assert settings.api_key_for_provider("groq") == "fixture-groq"
    assert {row["id"] for row in settings.autoProviders if row["enabled"]} == {"openrouter"}

    tools = ModelTools(settings)
    calls = []
    monkeypatch.setattr(
        tools._auto._transport, "request", lambda *args, **kwargs: calls.append(args)
    )
    tools.testConnection()
    assert calls[-1][0] == "https://openrouter.ai/api/v1/chat/completions"

    assert settings.setAutoProviderEnabled("groq", True)
    assert not tools.busy
    settings.removeAutoProviderKey("openrouter")
    assert not settings.api_key_for_provider("openrouter")
    tools.testConnection()
    assert calls[-1][0] == "https://api.groq.com/openai/v1/chat/completions"
