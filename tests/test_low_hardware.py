import json
from dataclasses import asdict
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from threading import Thread

import pytest
from PySide6.QtCore import QObject, Signal

from nina.application.desktop_chat import DesktopChatProvider, conversation_prompt
from nina.application.model_selection import colibri_base, desktop_chat_request
from nina.application.model_tools import ModelTools
from nina.core.settings import SettingsStore
from nina.core.settings_controller import SettingsController
from nina.platform.security.secret_store import InMemorySecretStore
from nina.sps.architecture import SPS_LAYERS
from nina.sps.layers.execution.modules.execution_adapters.voice.wake_session import WakeSession
from tests.test_controller import wait_for


@pytest.fixture
def settings(qapp):
    obj = SettingsController(SettingsStore(), InMemorySecretStore())
    obj.set("ai.providerId", "colibri")
    obj.set("ai.model", "tiny")
    obj.set("ai.lowMemory", True)
    return obj


@pytest.mark.parametrize(
    "url",
    [
        "http://example.org",
        "http://localhost@host",
        "http://127.0.0.1:0",
        "http://localhost:65536",
        "http://[::1]evil",
        "http://localhost/v1?key=abc",
    ],
)
def test_reject_nonlocal_or_ambiguous_endpoints(url):
    with pytest.raises(ValueError):
        colibri_base(url)


def test_colibri_local_server(settings):
    requests = []

    class Handler(BaseHTTPRequestHandler):
        def respond(self, body):
            self.send_response(200)
            self.end_headers()
            self.wfile.write(json.dumps(body).encode())

        def do_GET(self):
            requests.append((self.path, self.headers.get("Authorization")))
            self.respond({"data": [{"id": "tiny"}]})

        def do_POST(self):
            payload = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
            requests.append((self.path, self.headers.get("Authorization"), payload))
            self.respond({"choices": [{"message": {"content": "local answer"}}]})

    with ThreadingHTTPServer(("127.0.0.1", 0), Handler) as server:
        Thread(target=server.serve_forever, daemon=True).start()
        try:
            settings.set("ai.baseUrl", f"http://localhost:{server.server_port}/v1")
            tools = ModelTools(settings)
            tools.listModels()
            assert wait_for(lambda: tools.models == ["tiny"])
            tools.testConnection()
            assert wait_for(lambda: "verified" in tools.message)
            chat = DesktopChatProvider(settings)
            answers = []
            chat.reply.connect(answers.append)
            chat.request("Hi")
            assert wait_for(lambda: answers == ["local answer"])
            assert requests[0] == ("/v1/models", None)
            assert requests[-1][:2] == ("/v1/chat/completions", None)
            assert requests[-1][2]["max_tokens"] == 256
            assert requests[-1][2]["messages"][-1]["content"] == "Hi"
        finally:
            server.shutdown()


def test_ollama_limits(settings):
    settings.set("ai.providerId", "ollama")
    settings.set("ai.model", "small")
    turns = [
        dict(role="system", content="identity"),
        dict(role="user", content="x" * 4000),
        dict(role="assistant", content="old"),
        dict(role="user", content="ask"),
    ]
    body = desktop_chat_request(settings, turns).payload
    assert body["messages"] == [turns[0], turns[-1]]
    assert body["keep_alive"] == 0 and body["options"]["num_ctx"] == 2048
    settings.set("ai.lowMemory", False)
    assert desktop_chat_request(settings, turns).payload["messages"] == turns


def test_recall_only_for_local_routes(settings):
    settings.set("memory.notes", "Project Nina uses Python\nFavorite snack is toast")
    text = conversation_prompt(settings.values, "Which project?")["content"]
    assert "uses Python" in text and "toast" not in text
    settings.set("ai.providerId", "openai")
    assert "uses Python" not in conversation_prompt(settings.values, "project")["content"]


def test_nested_manifest():
    def check(path, node):
        assert (path / "__init__.py").is_file()
        children = node["subcomponents"]
        assert {x["key"] for x in children} == {p.parent.name for p in path.glob("*/__init__.py")}
        for child in children:
            check(path / child["key"], child)

    for layer in SPS_LAYERS:
        check(Path("src/nina/sps/layers") / layer.key / "modules", asdict(layer))


class Device(QObject):
    stateChanged = Signal()
    mutedChanged = Signal()
    final = Signal(str)
    failed = Signal(str)
    speechInputAvailable = True
    muted = False
    state = "idle"
    text = ""

    def submitText(self, text):
        self.text = text
        self.state = "thinking"
        self.stateChanged.emit()

    def toggleMicrophone(self):
        self.state = "listening"
        self.stateChanged.emit()

    def cancel(self):
        self.state = "idle"

    def stopAndSend(self):
        pass

    def stop(self):
        pass


def test_wake_privacy(settings):
    assistant, rec = Device(), Device()
    wake = WakeSession(assistant, settings, rec)
    assert not wake.active
    wake.setActive(True)
    assert wake.active
    rec.final.emit("I said hey Nina yesterday")
    assert not assistant.text
    rec.final.emit("Hey, Nina! Tell me a story")
    assert assistant.text == "Tell me a story"
    assistant.muted = True
    assistant.mutedChanged.emit()
    assert not wake.active
    assistant.muted = False
    settings.set("ai.providerId", "openai")
    settings.set("ai.model", "api")
    wake.setActive(True)
    assert not wake.active


def test_followup_and_interruption(settings):
    settings.set("voice.followup", True)
    assistant, rec = Device(), Device()
    wake = WakeSession(assistant, settings, rec)
    wake.setActive(True)
    rec.final.emit("Hey Nina, tell me about Python")
    wake.reply_ready()
    assistant.state = "idle"
    assistant.stateChanged.emit()
    assert wake.awaitingReply
    rec.final.emit("What about lists?")
    assert assistant.text == "What about lists?"
    wake.reply_ready()
    assistant.state = "speaking"
    assistant.stateChanged.emit()
    assistant.stopSpeaking = lambda: setattr(assistant, "state", "idle")
    rec.final.emit("stop")
    assert assistant.state == "speaking"
    rec.final.emit("Hey Nina, stop!")
    assert assistant.state == "idle" and not wake.awaitingReply
    wake.setActive(False)


def test_split_phrase(settings):
    assistant, rec = Device(), Device()
    wake = WakeSession(assistant, settings, rec)
    wake.setActive(True)
    rec.final.emit("Hey")
    rec.final.emit("Nina, what time is it?")
    assert assistant.text == "what time is it?"


def test_notes_restart_pause_forget(tmp_path, monkeypatch):
    path = tmp_path / "prefs.json"
    store = SettingsStore(path)
    assert store.update({"memory.notes": "Project Atlas\nProject Iris", "ai.providerId": "ollama"})
    store = SettingsStore(path)
    assert "Atlas" in conversation_prompt(store.all(), "project")["content"]
    assert store.set("memory.enabled", False)
    assert "Atlas" not in conversation_prompt(store.all(), "project")["content"]
    assert store.update({"memory.notes": "Project Iris", "memory.enabled": True})
    store = SettingsStore(path)
    answer = conversation_prompt(store.all(), "project")["content"]
    assert "Iris" in answer and "Atlas" not in answer
    monkeypatch.setattr(store, "_save", lambda: (_ for _ in ()).throw(OSError()))
    assert not store.set("memory.notes", "")
    assert store.get("memory.notes") == "Project Iris"


def test_presentation_tree(qapp):
    from nina.interfaces.desktop.views.code_graph import CodeGraphViewModel

    view = CodeGraphViewModel(Path("src/nina"))
    view.refresh()
    assert len(view.branches("", [])) == 10
    rows = view.branches("wake_phrase", [])
    assert [r["depth"] for r in rows] == [0, 1, 2, 3]
    for row in rows:
        view.inspect(row["name"])
        assert view.details["title"] == row["title"]
    assert "wake_request" in view.details["symbols"]


def test_cancelled_turn_cannot_arm_followup(settings):
    settings.set("voice.followup", True)
    assistant, rec = Device(), Device()
    wake = WakeSession(assistant, settings, rec)
    wake.setActive(True)
    rec.final.emit("Hey Nina, explain Python")
    assistant.cancel()
    assistant.stateChanged.emit()
    wake.reply_ready()
    assert not wake.awaitingReply
    rec.final.emit("Hey")
    rec.final.emit("Nina, explain tuples")
    wake.reply_ready()
    assistant.state = "idle"
    assistant.stateChanged.emit()
    assert wake.awaitingReply
    assistant.muted = True
    assistant.mutedChanged.emit()
    assert not wake.awaitingReply and not wake.active


def test_wake_interrupts_pending_turn_and_never_submits_speaker_audio(settings):
    assistant, rec = Device(), Device()
    wake = WakeSession(assistant, settings, rec)
    wake.setActive(True)
    rec.final.emit("Hey Nina, explain a compiler")
    rec.final.emit("Hey Nina, this is another question")
    assert assistant.state == "thinking" and assistant.text == "explain a compiler"
    rec.final.emit("ہے نینا، رک جاؤ")
    assert assistant.state == "idle"
    rec.final.emit("Hey Nina")
    assert assistant.state == "listening"
    wake.followup.stop()  # Waiting for the off-thread transcription.
    wake.setActive(False)
    assert assistant.state == "idle" and not wake.active


def test_keep_pending_stop_during_transition_to_playback(settings):
    assistant, rec = Device(), Device()
    rec.capture_mode = "interrupt"
    rec.busy = True
    wake = WakeSession(assistant, settings, rec)
    wake.setActive(True)
    assistant.state = "thinking"
    wake.end.start(2600)
    assistant.state = "speaking"
    assistant.stateChanged.emit()
    assert wake.end.isActive()
    assistant.muted = True
    assistant.mutedChanged.emit()
    assert not wake.active and not wake.end.isActive()


def test_specialist_routes_are_ollama_only(settings):
    settings.set("ai.codingModel", "coder")
    settings.set("ai.visionModel", "vision")
    assert desktop_chat_request(settings, [], task="coding").payload["model"] == "tiny"
    settings.set("ai.providerId", "ollama")
    settings.set("ai.model", "general")
    for task, model in [("coding", "coder"), ("vision", "vision"), ("chat", "general")]:
        assert desktop_chat_request(settings, [], task=task).payload["model"] == model
    settings.set("ai.codingModel", "example:cloud")
    with pytest.raises(ValueError, match="local model"):
        desktop_chat_request(settings, [], task="coding")


def test_low_memory_qwen_voice_budget(settings):
    settings.set("ai.providerId", "ollama")
    settings.set("ai.model", "qwen3:1.7b")
    turns = [{"role": "user", "content": "Hello"}]
    assert desktop_chat_request(settings, turns).payload["think"] is False
    settings.set("ai.model", "qwen2.5-coder:3b")
    assert "think" not in desktop_chat_request(settings, turns).payload
    settings.set("ai.model", "qwen3:1.7b")
    settings.set("ai.lowMemory", False)
    assert "think" not in desktop_chat_request(settings, turns).payload


def test_coding_budget_and_default_cloud_tag_guard(settings):
    settings.set("ai.providerId", "ollama")
    settings.set("ai.model", "coder")
    settings.set("ai.lowMemory", True)
    coding = desktop_chat_request(settings, [], task="coding")
    assert coding.payload["options"]["num_predict"] == 4096
    assert coding.payload["options"]["num_ctx"] == 8192
    assert desktop_chat_request(settings, []).payload["options"]["num_predict"] == 256
    settings.set("ai.model", "example:cloud")
    with pytest.raises(ValueError, match="local model"):
        desktop_chat_request(settings, [])


def test_history_recall_opt_in_and_forget(qapp, tmp_path):
    from nina.application.desktop_chat import DesktopChatProvider
    from nina.core.conversations import ConversationsController
    from nina.core.store import ConversationStore

    store = ConversationStore(tmp_path / "chat.db")
    old = store.create_conversation()
    store.add_message(old, "user", "My project Atlas needs a parser")
    store.add_message(old, "assistant", "Assistant guess Atlas is blue")
    history = ConversationsController(store)
    prefs = SettingsController(SettingsStore(), InMemorySecretStore())
    prefs.set("ai.providerId", "ollama")
    prefs.set("ai.model", "fixture")
    provider = DesktopChatProvider(prefs, conversations=history)
    calls = []
    provider._transport.request = lambda *args, **kw: calls.append(args[2])
    provider.request("What about Atlas?")
    assert "needs a parser" not in str(calls[-1])
    prefs.set("memory.historyRecall", True)
    provider.request("What about Atlas?")
    assert "needs a parser" in str(calls[-1])
    assert "Assistant guess" not in str(calls[-1])
    prefs.set("memory.enabled", False)
    provider.request("What about Atlas?")
    assert "needs a parser" not in str(calls[-1])
    prefs.set("memory.enabled", True)
    store.delete(old)
    provider.request("What about Atlas?")
    assert "needs a parser" not in str(calls[-1])
    store.close()
