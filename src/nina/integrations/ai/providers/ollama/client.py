"""Read installed models and run a single text turn strictly over loopback."""

import json
from urllib.error import URLError
from urllib.request import HTTPRedirectHandler, ProxyHandler, Request, build_opener

from nina.model_gateway.contracts import LocalModelError

_BASE_URL = "http://127.0.0.1:11434"
_MAX_RESPONSE_BYTES = 2 * 1024 * 1024


class _NoRedirect(HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None


class OllamaProvider:
    def __init__(self, timeout_seconds: float = 120):
        self._timeout = timeout_seconds
        self._opener = build_opener(ProxyHandler({}), _NoRedirect())

    def _request(self, path: str, payload: dict | None = None) -> dict:
        data = None if payload is None else json.dumps(payload).encode("utf-8")
        request = Request(
            _BASE_URL + path,
            data=data,
            headers={"Accept": "application/json", "Content-Type": "application/json"},
        )
        try:
            with self._opener.open(request, timeout=self._timeout) as response:
                raw = response.read(_MAX_RESPONSE_BYTES + 1)
        except (URLError, OSError, ValueError) as error:
            raise LocalModelError(
                "Could not use local Ollama. Check that it is running and the model is installed."
            ) from error
        if len(raw) > _MAX_RESPONSE_BYTES:
            raise LocalModelError("Local Ollama returned a response larger than 2 MiB.")
        try:
            body = json.loads(raw)
        except (ValueError, UnicodeError) as error:
            raise LocalModelError("Local Ollama returned invalid JSON.") from error
        if not isinstance(body, dict):
            raise LocalModelError("Local Ollama returned an unexpected response.")
        return body

    def list_models(self) -> tuple[str, ...]:
        models = self._request("/api/tags").get("models")
        if not isinstance(models, list):
            raise LocalModelError("Local Ollama returned an invalid model list.")
        names = {
            model["name"]
            for model in models
            if isinstance(model, dict)
            and isinstance(model.get("name"), str)
            and model["name"].strip()
        }
        return tuple(sorted(names))

    def chat(self, model: str, prompt: str) -> str:
        body = self._request(
            "/api/chat",
            {
                "model": model,
                "messages": [{"role": "user", "content": prompt}],
                "stream": False,
            },
        )
        message = body.get("message")
        content = message.get("content") if isinstance(message, dict) else None
        if not isinstance(content, str) or not content.strip():
            raise LocalModelError("Local Ollama did not return a text model reply.")
        return content
