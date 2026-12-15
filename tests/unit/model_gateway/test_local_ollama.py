import json
from urllib.error import URLError

import pytest

from nina.integrations.ai.providers.ollama import OllamaProvider
from nina.model_gateway.contracts import LocalModelError
from nina.model_gateway.routing_engine import LocalModelGateway


class Response:
    def __init__(self, payload):
        self.payload = payload

    def read(self, limit):
        return json.dumps(self.payload).encode()[:limit]

    def __enter__(self):
        return self

    def __exit__(self, *args):
        pass


def test_lists_models_and_sends_only_a_local_text_turn(monkeypatch):
    calls = []

    def handle(self, request, timeout):
        calls.append(request)
        if request.get_method() == "GET":
            return Response({"models": [{"name": "qwen3:4b"}, {"name": "qwen3:1.7b"}]})
        return Response({"message": {"content": "Hello from Nina"}})

    monkeypatch.setattr("urllib.request.OpenerDirector.open", handle)
    gateway = LocalModelGateway(OllamaProvider())
    assert gateway.models() == ("qwen3:1.7b", "qwen3:4b")
    assert gateway.chat("qwen3:4b", "Hello") == "Hello from Nina"
    assert [call.full_url for call in calls] == [
        "http://127.0.0.1:11434/api/tags",
        "http://127.0.0.1:11434/api/chat",
    ]
    assert json.loads(calls[1].data) == {
        "model": "qwen3:4b",
        "messages": [{"role": "user", "content": "Hello"}],
        "stream": False,
    }


def test_gateway_reports_unavailable_without_remote_fallback(monkeypatch):
    def no_server(self, request, timeout):
        raise URLError("offline")

    monkeypatch.setattr("urllib.request.OpenerDirector.open", no_server)
    with pytest.raises(LocalModelError, match="local Ollama"):
        LocalModelGateway(OllamaProvider()).chat("qwen3:4b", "Private text")


def test_rejects_malformed_model_output(monkeypatch):
    monkeypatch.setattr("urllib.request.OpenerDirector.open", lambda *a, **k: Response({}))
    with pytest.raises(LocalModelError, match="model reply"):
        LocalModelGateway(OllamaProvider()).chat("qwen3:4b", "Hello")


def test_local_transport_disables_proxy_and_refuses_redirect(monkeypatch):
    from urllib.request import ProxyHandler, Request

    from nina.integrations.ai.providers.ollama.client import _NoRedirect

    monkeypatch.setenv("HTTP_PROXY", "http://192.0.2.1:8080")
    redirect = _NoRedirect().redirect_request(
        Request("http://127.0.0.1:11434/api/chat"),
        None,
        307,
        "redirect",
        {},
        "http://192.0.2.1/chat",
    )
    assert redirect is None
    assert all(
        not handler.proxies
        for handler in OllamaProvider()._opener.handlers
        if isinstance(handler, ProxyHandler)
    )
