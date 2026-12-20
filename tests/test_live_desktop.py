import pytest

from nina.application.model_selection import desktop_chat_request
from nina.core.settings import SettingsStore
from nina.core.settings_controller import SettingsController
from nina.platform.security.secret_store import InMemorySecretStore


def test_switching_preserves_models_but_requires_explicit_cloud_permission(qapp):
    settings = SettingsController(SettingsStore(), InMemorySecretStore())
    settings.set("ai.providerId", "ollama")
    settings.set("ai.model", "qwen3:4b")
    settings.set("ai.providerId", "openai")
    assert not settings.values["ai.cloudApproved"]
    settings.set("ai.model", "example-cloud-model")
    settings.set("ai.cloudApproved", True)
    settings.set("ai.providerId", "ollama")
    assert settings.values["ai.model"] == "qwen3:4b"
    assert not settings.values["ai.cloudApproved"]
    settings.set("ai.providerId", "openai")
    assert settings.values["ai.model"] == "example-cloud-model"
    assert not settings.values["ai.cloudApproved"]


def test_route_only_sends_when_explicitly_authorized(qapp):
    settings = SettingsController(SettingsStore(), InMemorySecretStore())
    settings.set("ai.providerId", "openai")
    settings.set("ai.model", "model-name")
    messages = [{"role": "user", "content": "private"}]
    with pytest.raises(ValueError, match="Allow cloud"):
        desktop_chat_request(settings, messages)
    settings.set("ai.cloudApproved", True)
    assert settings.saveApiKey("private-key-example")
    route = desktop_chat_request(settings, messages)
    assert route.url.startswith("https://api.openai.com/")
    assert route.payload["messages"] == messages
    settings.set("ai.model", "different-model")
    assert not settings.values["ai.cloudApproved"]


def test_local_route_refuses_nonloopback_configuration(qapp):
    settings = SettingsController(SettingsStore(), InMemorySecretStore())
    settings.set("ai.providerId", "ollama")
    settings.set("ai.baseUrl", "https://example.com")
    settings.set("ai.model", "qwen3:4b")
    with pytest.raises(ValueError, match="loopback"):
        desktop_chat_request(settings, [{"role": "user", "content": "stay private"}])


def test_local_desktop_entry_point_chat_and_settings_without_cloud(qapp):
    import json
    from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
    from threading import Thread

    import shiboken6
    from PySide6.QtCore import QObject

    from nina.app import create_engine
    from nina.core.conversations import ConversationsController
    from nina.core.store import ConversationStore
    from tests.test_controller import wait_for

    calls = []

    class Fixture(BaseHTTPRequestHandler):
        def log_message(self, *_args):
            pass

        def reply(self, body):
            blob = json.dumps(body).encode()
            self.send_response(200)
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(blob)))
            self.end_headers()
            self.wfile.write(blob)

        def do_GET(self):
            calls.append((self.path, None))
            self.reply({"models": [{"name": "fixture-model"}]})

        def do_POST(self):
            payload = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
            calls.append((self.path, payload))
            if self.path == "/api/pull":
                self.reply({"status": "success"})
            else:
                self.reply({"message": {"content": "Verified fixture reply."}})

    with ThreadingHTTPServer(("127.0.0.1", 0), Fixture) as server:
        thread = Thread(target=server.serve_forever, daemon=True)
        thread.start()
        try:
            settings = SettingsController(SettingsStore(), InMemorySecretStore())
            settings.set("general.onboardingDone", True)
            settings.set("voice.speakReplies", False)
            settings.set("ai.providerId", "ollama")
            settings.set("ai.model", "fixture-model")
            settings.set("ai.baseUrl", f"http://127.0.0.1:{server.server_port}")
            conv = ConversationsController(ConversationStore(":memory:"))
            engine = create_engine(qapp, conversations=conv, settings=settings)
            try:
                win = engine.rootObjects()[0]
                assistant = engine.rootContext().contextProperty("Assistant")
                models = engine.rootContext().contextProperty("ModelTools")
                assert wait_for(lambda: assistant.state == "idle", 1500)
                assistant.submitText("Hello from desktop.")
                assert wait_for(lambda: conv.messageCount == 2)
                assert assistant.replyText == "Verified fixture reply."
                assistant.submitText("And a follow-up?")
                assert wait_for(lambda: conv.messageCount == 4)
                assert calls[-1][0] == "/api/chat"
                messages = calls[-1][1]["messages"]
                assert messages[0]["role"] == "system"
                assert "You are Nina" in messages[0]["content"]
                assert messages[1:] == [
                    {"role": "user", "content": "Hello from desktop."},
                    {"role": "assistant", "content": "Verified fixture reply."},
                    {"role": "user", "content": "And a follow-up?"},
                ]
                win.setProperty("page", "settings")
                loader = win.findChild(QObject, "pageLoader")
                loader.property("item").setProperty("tab", "ai")
                models.listModels()
                assert wait_for(lambda: models.models == ["fixture-model"])
                models.pullModel("fixture-model")
                assert wait_for(lambda: "Model downloaded" in models.message)
                models.testConnection()
                assert wait_for(lambda: "Connection verified" in models.message)
                assert calls[-1][1]["messages"] == [
                    {"role": "user", "content": "Connection check. Reply with OK."}
                ]
                assert not win.grabWindow().isNull()
                win.setProperty("page", "graph")
                graph = engine.rootContext().contextProperty("CodeGraph")
                assert wait_for(lambda: graph.moduleCount > 100)
                assert not win.grabWindow().isNull()
            finally:
                shiboken6.delete(engine)
        finally:
            server.shutdown()
            thread.join(timeout=2)


def test_custom_key_is_not_reused_after_endpoint_change(qapp):
    settings = SettingsController(SettingsStore(), InMemorySecretStore())
    settings.set("ai.providerId", "custom_openai_compatible")
    settings.set("ai.baseUrl", "https://models.example.com/v1")
    settings.set("ai.model", "listed-model")
    assert settings.saveApiKey("example-secret-key")
    settings.set("ai.cloudApproved", True)
    messages = [{"role": "user", "content": "text"}]
    route = desktop_chat_request(settings, messages)
    assert route.headers["Authorization"] == "Bearer example-secret-key"
    settings.set("ai.baseUrl", "https://alternate.example.com/v1")
    assert not settings.values["ai.cloudApproved"]
    settings.set("ai.cloudApproved", True)
    with pytest.raises(ValueError, match="saved key needs resetting"):
        desktop_chat_request(settings, messages)
