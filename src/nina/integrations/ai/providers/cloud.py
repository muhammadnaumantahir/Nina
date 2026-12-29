"""Build and interpret cloud text requests without sending network traffic.

The caller authorizes remote routes and owns TLS verification, redirect handling,
timeouts and credential retrieval. Only a configured route receives its key.
"""

from __future__ import annotations

import ipaddress
import re
from types import MappingProxyType
from urllib.parse import urlsplit

_BASE_URLS = (
    {
        "cerebras": "https://api.cerebras.ai/v1",
        "zai": "https://api.z.ai/api/paas/v4",
        "nvidia": "https://integrate.api.nvidia.com/v1",
        "cohere": "https://api.cohere.ai/compatibility/v1",
        "huggingface": "https://router.huggingface.co/v1",
        "freellmapi": "http://127.0.0.1:3001/v1",
        "openai": "https://api.openai.com/v1",
        "groq": "https://api.groq.com/openai/v1",
        "openrouter": "https://openrouter.ai/api/v1",
        "together": "https://api.together.ai/v1",
        "deepseek": "https://api.deepseek.com",
        "mistral": "https://api.mistral.ai/v1",
        "anthropic": "https://api.anthropic.com/v1",
        "google_gemini": "https://generativelanguage.googleapis.com/v1beta",
    }
)
CLOUD_PROVIDER_BASE_URLS = MappingProxyType(_BASE_URLS)


def register_providers(extra: dict[str, str]) -> None:
    """Add reviewed catalog endpoints; built-in addresses are never replaced."""
    for pid, url in extra.items():
        _BASE_URLS.setdefault(pid, url.rstrip("/"))


_CUSTOM_PROVIDER = "custom_openai_compatible"
_CHAT_ROUTE = "/chat/completions"
_CUSTOM_URL_ERROR = "Enter a valid HTTPS base URL without credentials, queries or fragments."
_EMPTY_REPLY_ERROR = "The selected provider returned no readable text reply."
_DNS_LABEL = re.compile(r"[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?", re.ASCII)
_URL_PATH = re.compile(r"[a-zA-Z0-9._~/\-]*", re.ASCII)
_GEMINI_MODEL = re.compile(r"[a-zA-Z0-9][a-zA-Z0-9._-]*", re.ASCII)


def _custom_base(endpoint: str) -> str:
    # Reject ambiguous strings before handing the reconstructed URL to a second parser (QUrl).
    if not endpoint.isascii() or any(not (33 <= ord(c) <= 126) or c in "\\@?#%" for c in endpoint):
        raise ValueError(_CUSTOM_URL_ERROR)
    try:
        parts = urlsplit(endpoint)
        host = parts.hostname
        port = parts.port
    except ValueError:
        raise ValueError(_CUSTOM_URL_ERROR) from None
    if (
        parts.scheme != "https"
        or not host
        or port == 0
        or parts.netloc.endswith(":")
        or not _URL_PATH.fullmatch(parts.path)
        or any(seg in (".", "..") for seg in parts.path.split("/"))
    ):
        raise ValueError(_CUSTOM_URL_ERROR)
    try:
        address = ipaddress.ip_address(host)
    except ValueError:
        if len(host) > 253 or not all(_DNS_LABEL.fullmatch(label) for label in host.split(".")):
            raise ValueError(_CUSTOM_URL_ERROR) from None
        authority = host
    else:
        authority = f"[{address}]" if address.version == 6 else str(address)
    if port is not None:
        authority = f"{authority}:{port}"
    # Require the same parsed authority, not a substring such as an IPv6 literal
    # followed by unexpected text or an alternate URI authority parser boundary.
    if parts.netloc.lower() != authority:
        raise ValueError(_CUSTOM_URL_ERROR)
    return f"https://{authority}{parts.path.rstrip('/')}"


def _base_for(provider_id: str, endpoint: str) -> str:
    if provider_id == _CUSTOM_PROVIDER:
        return _custom_base(endpoint)
    base = CLOUD_PROVIDER_BASE_URLS.get(provider_id)
    if base is None:
        raise ValueError("This cloud provider is not supported.")
    if endpoint and endpoint.rstrip("/") != base:
        raise ValueError("This provider uses its official endpoint; clear the custom address.")
    return base


def _clean_messages(messages: list[dict[str, str]]) -> list[dict[str, str]]:
    cleaned = []
    for msg in messages:
        if not isinstance(msg, dict):
            raise ValueError("The conversation contains an invalid message.")
        role, content = msg.get("role"), msg.get("content")
        if role not in ("system", "user", "assistant") or not isinstance(content, str):
            raise ValueError("The conversation contains an invalid text message.")
        if content.strip():
            cleaned.append({"role": role, "content": content})
    if not any(msg["role"] == "user" for msg in cleaned):
        raise ValueError("Enter a user message before sending.")
    return cleaned


def cloud_request(
    provider_id: str, endpoint: str, model: str, key: str, messages: list[dict[str, str]]
) -> tuple[str, dict[str, str], dict]:
    """Return the URL, headers and JSON body for one configured text-chat request."""
    if provider_id == "cloudflare":
        account, separator, token = key.partition(":")
        if endpoint or not separator or not re.fullmatch(r"[a-fA-F0-9]{32}", account) or not token:
            raise ValueError("Enter a Cloudflare key as account_id:token.")
        base = f"https://api.cloudflare.com/client/v4/accounts/{account}/ai/v1"
        key = token
    else:
        base = _base_for(provider_id, endpoint)
    if (provider_id != _CUSTOM_PROVIDER and not key) or any(not (33 <= ord(c) <= 126) for c in key):
        raise ValueError("Enter a valid API key for the selected provider.")
    model = model.strip()
    if not model:
        raise ValueError("Choose a model for the selected provider.")
    normalized = _clean_messages(messages)
    headers = {"Content-Type": "application/json", "Accept": "application/json"}

    if provider_id in ("anthropic", "google_gemini"):
        system = "\n\n".join(msg["content"] for msg in normalized if msg["role"] == "system")
        dialogue = [msg for msg in normalized if msg["role"] != "system"]
        if provider_id == "anthropic":
            body = {"model": model, "messages": dialogue, "max_tokens": 2048}
            if system:
                body["system"] = system
            headers.update({"x-api-key": key, "anthropic-version": "2023-06-01"})
            return f"{base}/messages", headers, body

        model = model.removeprefix("models/")
        if not _GEMINI_MODEL.fullmatch(model):
            raise ValueError("Enter a valid Gemini model ID.")
        body = {
            "contents": [
                {
                    "role": "model" if msg["role"] == "assistant" else "user",
                    "parts": [{"text": msg["content"]}],
                }
                for msg in dialogue
            ]
        }
        if system:
            body["systemInstruction"] = {"parts": [{"text": system}]}
        headers["x-goog-api-key"] = key
        return f"{base}/models/{model}:generateContent", headers, body

    if key:
        headers["Authorization"] = f"Bearer {key}"
    route = base if base.endswith(_CHAT_ROUTE) else base + _CHAT_ROUTE
    return route, headers, {"model": model, "messages": normalized, "stream": False}


def _first_item(value: object) -> dict:
    if isinstance(value, list) and value and isinstance(value[0], dict):
        return value[0]
    return {}


def _text_parts(parts: object, *, gemini: bool = False) -> str:
    if not isinstance(parts, list):
        return ""
    return "\n".join(
        part["text"]
        for part in parts
        if isinstance(part, dict)
        and (not part.get("thought") if gemini else part.get("type") == "text")
        and isinstance(part.get("text"), str)
        and part["text"].strip()
    )


def cloud_reply(provider_id: str, value: dict) -> str:
    """Decode public assistant text; never reflect raw upstream errors into the UI."""
    if not isinstance(value, dict):
        raise ValueError(_EMPTY_REPLY_ERROR)
    if provider_id == "anthropic":
        text = _text_parts(value.get("content"))
    elif provider_id == "google_gemini":
        content = _first_item(value.get("candidates")).get("content")
        text = _text_parts(content.get("parts"), gemini=True) if isinstance(content, dict) else ""
    elif provider_id in CLOUD_PROVIDER_BASE_URLS or provider_id in {_CUSTOM_PROVIDER, "cloudflare"}:
        message = _first_item(value.get("choices")).get("message")
        content = message.get("content") if isinstance(message, dict) else None
        text = content if isinstance(content, str) else _text_parts(content)
    else:
        raise ValueError("This cloud provider is not supported.")
    if not text.strip():
        raise ValueError(_EMPTY_REPLY_ERROR)
    return text.strip()
