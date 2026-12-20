from types import SimpleNamespace
from unittest.mock import MagicMock

import pytest

from nina import verify
from nina.application.model_transport import JsonTransport
from nina.core.settings import SettingsStore
from nina.core.settings_controller import SettingsController
from nina.platform.security.secret_store import InMemorySecretStore
from nina.sps.layers.execution.modules.action_dispatch.desktop import input as desktop


def test_live_samples(qapp, tmp_path, monkeypatch):
    settings = SettingsController(SettingsStore(), InMemorySecretStore(), str(tmp_path))
    settings.set("ai.providerId", "ollama")
    settings.set("ai.model", "fixture")
    fixed = verify.SOURCE.replace("a - b", "a + b")
    stages = []

    def request(self, url, headers, payload, **kwargs):
        answer = "red" if "images" in payload["messages"][-1] else fixed
        self.done.emit({"message": {"content": answer}})

    def run(self, job, source):
        stages.append(job)
        self.job = job
        ok = source == fixed
        self.scored(
            dict(
                ids=["test_add", "test_negative"],
                failed=int(not ok),
                skipped=0,
                ms=1,
                ok=ok,
                log="",
            )
        )

    monkeypatch.setattr(JsonTransport, "request", request)
    monkeypatch.setattr(verify.Evolution, "run", run)
    assert verify.vision_check(settings)
    assert verify.evolution_check(settings)
    assert stages == ["baseline", "candidate"]


@pytest.mark.parametrize("change", ["focus", "cursor", "overlay", "modifier", "none"])
def test_reviewed_click(monkeypatch, change):
    api = MagicMock()
    monkeypatch.setattr(desktop.ctypes, "windll", SimpleNamespace(user32=api), raising=False)
    monkeypatch.setattr(desktop, "windows", lambda: {5: (1, "demo")})
    api.GetForegroundWindow.side_effect = [5, 6 if change == "focus" else 5]
    api.WindowFromPoint.side_effect = [5, 8 if change == "overlay" else 5]
    api.GetAncestor.return_value = 5
    api.GetAsyncKeyState.return_value = 0x8000 if change == "modifier" else 0

    def rect(hwnd, ref):
        ref._obj.right = ref._obj.bottom = 100
        return True

    def cursor(ref):
        ref._obj.x = 12 if change == "cursor" else 10
        ref._obj.y = 10
        return True

    api.GetClientRect.side_effect = rect
    api.GetCursorPos.side_effect = cursor
    action = desktop.Input("Left click", 5, (1, "demo"), 10, 10)
    if change == "none":
        action.apply()
        assert api.mouse_event.call_count == 2
    else:
        with pytest.raises(ValueError):
            action.apply()
        api.mouse_event.assert_not_called()


def test_unicode_input_payload():
    from unittest.mock import MagicMock

    from nina.sps.layers.execution.modules.action_dispatch.desktop.input import send_text

    api = MagicMock()
    captured = []

    def send(count, items, size):
        captured.extend(
            (items[i].payload.keyboard.scan, items[i].payload.keyboard.flags) for i in range(count)
        )
        return count

    api.SendInput.side_effect = send
    send_text(api, "A ن")
    assert captured == [(ord(ch), flag) for ch in "A ن" for flag in (4, 6)]
    with pytest.raises(ValueError):
        send_text(api, "unsafe\ncommand")


def test_embedding_check(qapp, tmp_path, monkeypatch):
    settings = SettingsController(SettingsStore(), InMemorySecretStore(), str(tmp_path))
    settings.set("ai.providerId", "ollama")
    calls = []

    def request(self, url, headers=None, payload=None, **kwargs):
        calls.append(url)
        if url.endswith("/api/tags"):
            self.done.emit({"models": [{"name": "embed:latest", "digest": "v1", "size": 1000}]})
        else:
            self.done.emit(
                {"embeddings": [[0, 1] if "Pasta" in text else [1, 0] for text in payload["input"]]}
            )

    monkeypatch.setattr(JsonTransport, "request", request)
    assert verify.embedding_check(settings, "embed")
    assert len(calls) == 3
    assert not (tmp_path / "knowledge.sqlite3").exists()
