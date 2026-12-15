"""Compose explicitly selected local and remote provider routes for the desktop."""

from dataclasses import dataclass
from urllib.parse import urlsplit

from nina.platform.security.secret_store import SecretStoreUnavailable


@dataclass(frozen=True)
class ChatRequest:
    provider: str
    url: str
    headers: dict[str, str]
    payload: dict


def ollama_origin(endpoint: str) -> str:
    try:
        url = urlsplit(endpoint or "http://127.0.0.1:11434")
        port = 11434 if url.port is None else url.port
    except ValueError as error:
        raise ValueError("Use an Ollama loopback address with a valid port.") from error
    if (
        port == 0
        or url.scheme != "http"
        or url.hostname not in {"127.0.0.1", "localhost", "::1"}
        or url.username is not None
        or url.password is not None
        or url.query
        or url.fragment
        or url.path.rstrip("/")
    ):
        raise ValueError("Use an Ollama loopback address such as http://127.0.0.1:11434.")
    host = "[::1]" if url.hostname == "::1" else "127.0.0.1"
    return f"http://{host}:{port}"


def desktop_chat_request(settings, messages: list[dict[str, str]]) -> ChatRequest:
    prefs = settings.values
    provider = prefs["ai.providerId"]
    model = prefs["ai.model"].strip()
    endpoint = prefs["ai.baseUrl"]
    if not model:
        raise ValueError("Choose or enter a model in Settings → AI Configuration.")
    if provider == "ollama":
        return ChatRequest(
            provider,
            ollama_origin(endpoint) + "/api/chat",
            {},
            {"model": model, "messages": messages, "stream": False},
        )
    if settings.currentProvider.get("provider_type") != "cloud":
        raise ValueError("Choose a supported provider in AI Configuration.")
    if not prefs["ai.cloudApproved"]:
        raise ValueError("Allow cloud requests for this provider in AI Configuration first.")
    try:
        key = settings.api_key_for_active_provider()
    except SecretStoreUnavailable as error:
        raise ValueError(
            "Secure credential storage is unavailable or the saved key needs resetting."
        ) from error
    if settings.currentProvider.get("credential_required") and not key:
        raise ValueError("Save this provider's API key in Settings → AI Configuration.")
    from nina.integrations.ai.providers.cloud import cloud_request

    url, headers, payload = cloud_request(provider, endpoint, model, key, messages)
    return ChatRequest(provider, url, headers, payload)


def desktop_chat_reply(provider: str, data: dict) -> str:
    if provider == "ollama":
        message = data.get("message")
        answer = message.get("content") if isinstance(message, dict) else None
        if not isinstance(answer, str) or not answer.strip():
            raise ValueError("Ollama returned no text reply. Try another model or prompt.")
        return answer
    from nina.integrations.ai.providers.cloud import cloud_reply

    return cloud_reply(provider, data)
