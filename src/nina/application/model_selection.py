"""Compose explicitly selected local and remote provider routes for the desktop."""

from dataclasses import dataclass
from urllib.parse import urlsplit

from nina.platform.security.secret_store import SecretStoreUnavailable
from nina.sps.layers.adaptation.modules.configuration_adaptation.inference.low_memory import (
    compact_history,
)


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


def colibri_base(endpoint: str) -> str:
    import re

    match = re.fullmatch(
        r"http://(127[.]0[.]0[.]1|localhost|\[::1\])(?::([0-9]{1,5}))?(?:/v1)?/?",
        endpoint or "http://127.0.0.1:8000",
    )
    if not match or not 1 <= int(match[2] or 8000) <= 65535:
        raise ValueError("Use a Colibri loopback URL such as http://127.0.0.1:8000/v1.")
    host = "[::1]" if match[1] == "[::1]" else "127.0.0.1"
    return f"http://{host}:{int(match[2] or 8000)}/v1"


def selected_model(prefs, task="chat"):
    """Specialized tags apply only to the configured local Ollama server."""
    key = {"vision": "ai.visionModel", "coding": "ai.codingModel", "urdu": "ai.urduModel"}.get(task)
    if key and prefs["ai.providerId"] == "ollama":
        tag = prefs.get(key, "").strip()
        if tag:
            if tag.lower().endswith(("-cloud", ":cloud")):
                raise ValueError("Choose an installed local model for this task.")
            return tag
    model = prefs["ai.model"].strip()
    if prefs["ai.providerId"] == "ollama" and model.lower().endswith(("-cloud", ":cloud")):
        raise ValueError("Choose an installed local model.")
    return model or "auto" if prefs["ai.providerId"] == "freellmapi" else model


def cloud_credentials(settings):
    if settings.currentProvider.get("provider_type") != "cloud":
        raise ValueError("Choose a supported provider in AI Configuration.")
    if not settings.values["ai.cloudApproved"]:
        raise ValueError("Allow cloud requests for this provider in AI Configuration first.")
    try:
        key = settings.api_key_for_active_provider()
    except SecretStoreUnavailable as error:
        raise ValueError(
            "Secure credential storage is unavailable or the saved key needs resetting."
        ) from error
    if settings.currentProvider.get("credential_required") and not key:
        raise ValueError("Save this provider's API key in Settings → AI Configuration.")
    if key and any(not 33 <= ord(char) <= 126 for char in key):
        raise ValueError("Enter a valid API key for the selected provider.")
    return key


def desktop_chat_request(settings, messages: list[dict], *, task="chat") -> ChatRequest:
    prefs = settings.values
    provider = prefs["ai.providerId"]
    model = selected_model(prefs, task)
    endpoint = prefs["ai.baseUrl"]
    if not model:
        raise ValueError("Choose or enter a model in Settings → AI Configuration.")
    if provider in {"colibri", "ollama"} and prefs.get("ai.lowMemory"):
        messages = compact_history(messages)
    if provider == "colibri":
        return ChatRequest(
            provider,
            colibri_base(endpoint) + "/chat/completions",
            {},
            {
                "model": model,
                "messages": messages,
                "stream": False,
                "max_tokens": 4096
                if task == "coding"
                else 256
                if prefs.get("ai.lowMemory")
                else 1024,
            },
        )
    if provider == "ollama":
        payload = {"model": model, "messages": messages, "stream": False}
        if prefs.get("ai.lowMemory"):
            if model.partition(":")[0] in {"qwen3", "qwen3.5"}:
                # Preserve the short response budget for the spoken answer.
                payload["think"] = False
            payload.update(options={"num_ctx": 2048, "num_predict": 256}, keep_alive=0)
        if task == "coding":
            payload.setdefault("options", {})["temperature"] = 0.1
            # Coding returns complete modules, which require a larger output budget.
            if prefs.get("ai.lowMemory"):
                payload["options"].update(num_ctx=8192, num_predict=4096)
                payload["keep_alive"] = 0
        return ChatRequest(
            provider,
            ollama_origin(endpoint) + "/api/chat",
            {},
            payload,
        )
    key = cloud_credentials(settings)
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

    return cloud_reply("custom_openai_compatible" if provider == "colibri" else provider, data)
