import json
import os
import sys
import threading
import time
from types import SimpleNamespace

import pytest
from PySide6.QtCore import QObject, QUrl, Signal
from PySide6.QtQml import QQmlApplicationEngine

from nina.application.assistant_tools import AssistantTools
from nina.application.model_transport import JsonTransport
from nina.integrations.speech.speaker_filter import SpeakerFilter
from nina.integrations.speech.voice_profile import ProtectedProfile
from nina.integrations.workstation import preview, recycle
from nina.sps.layers.cognitive.modules.intent_interpretation.assistant_plan import (
    proposal,
    sequence,
)
from nina.sps.layers.governance.modules.approval_gates.privacy import redact
from tests.test_controller import wait_for
from tests.test_everyday import Fake


class Config(QObject):
    changed = Signal(str)
    values = {"ai.providerId": "ollama", "ai.baseUrl": "http://127.0.0.1:11434", "ai.model": "test"}


@pytest.fixture
def tools(qapp, tmp_path):
    fake = Fake()
    fake.settings = Config()
    fake.settings.dataFolder = str(tmp_path)
    panel = AssistantTools(fake, fake, fake)
    yield panel
    panel.stop()
    panel.sample.stop()


@pytest.mark.parametrize(
    "line,expected",
    [
        ("Mera laptop slow chal raha hai", "performance"),
        ("Nina, zara awaaz 55 kar do", "volume"),
        ("Sargodha ka mausam batao", "weather"),
        ("Please check my PC performance", "performance"),
        ("pilot discover Save", "discover"),
        ("monitor 2 explain this", "monitor"),
        ("active window describe", "active"),
        ("pilot scroll Edge | down", "scroll"),
    ],
)
def test_bilingual(line, expected):
    assert sequence(line)[0][0] == expected


@pytest.mark.parametrize(
    "bad",
    [
        "[]",
        '["launch arbitrary program"]',
        '["learn my voice"]',
        '["volume 101"]',
        '["read clipboard"]',
        '["plan recursion"]',
        '["pilot windows",42]',
    ],
)
def test_plan_rejected(bad):
    with pytest.raises(ValueError):
        proposal(bad, {"clipboard"})


def test_plan_lifecycle(tools, monkeypatch):
    requests = []
    monkeypatch.setattr(tools.model, "request", lambda *args: requests.append(args))
    tools.route("plan check health and list windows")
    assert not requests
    tools.approve()
    assert requests and tools.working
    tools.generated({"message": {"content": json.dumps(["pc health", "pilot windows"])}})
    assert tools.review.pending[0] == ("health", "") and tools.queue == [("windows", "")]
    tools.approve()
    assert wait_for(lambda: tools.hasNext)
    assert not tools.review.pending
    tools.nextStep()
    assert tools.review.pending[0] == ("windows", "")
    tools.stop()
    assert not tools.hasNext and not tools.review.pending
    tools.generated({"message": {"content": '["mute"]'}})
    assert not tools.review.pending


def test_permissions_and_context(tools):
    tools.route("pilot inspect Editor then pilot click Editor | Save")
    assert tools.queue == [("click", "Editor | Save")]
    tools.option("click", False)
    assert not tools.queue and not tools.review.pending
    tools.previous = ("inspect", "Editor")
    tools.route("click Save")
    assert "disabled" in tools.note
    tools.option("click", True)
    tools.previous = ("inspect", "Editor")
    tools.route("click Save")
    assert tools.review.pending[0] == ("click", "Editor | Save")
    tools.option("gmail", False)
    tools.route("daily brief Lahore")
    assert not tools.review.pending


def test_voice_profile(monkeypatch, tmp_path):
    monkeypatch.setitem(
        sys.modules,
        "win32crypt",
        SimpleNamespace(
            CryptProtectData=lambda data, *_: data[::-1],
            CryptUnprotectData=lambda data, *_: ("", data[::-1]),
        ),
    )
    profile = ProtectedProfile(tmp_path)
    speaker = SpeakerFilter(profile)
    speaker.reset(True)
    speaker.extract = lambda x: [1.0] * 16
    for _ in range(3):
        assert speaker.check(b"x")
    other = SpeakerFilter(profile)
    other.extract = speaker.extract
    assert other.samples and not other.check(b"x") and other.confidence == pytest.approx(1)
    other.remember_output("The time is eleven.")
    assert other.echoes("the time is eleven")
    assert not other.echoes("stop")
    profile.path.write_bytes(b"bad")
    assert SpeakerFilter(profile).blocked
    other.reset()
    assert not profile.path.exists()


def test_noise_gate():
    np = pytest.importorskip("numpy")
    samples = np.array([20] * 3200 + [1000] * 3200, dtype="<i2")
    clean = np.frombuffer(SpeakerFilter().reduce_noise(samples.tobytes()), dtype="<i2")
    assert clean[0] < 20 and clean[-1] == 1000


def test_cleanup_stale(tmp_path, monkeypatch):
    sent = []
    monkeypatch.setitem(sys.modules, "send2trash", SimpleNamespace(send2trash=sent.append))
    old = tmp_path / "old.tmp"
    old.write_bytes(b"demo")
    before = time.time() - 86400 * 10
    os.utime(old, (before, before))
    (tmp_path / "recent.tmp").touch()
    (tmp_path / "keep.txt").touch()
    reviewed = preview(tmp_path)
    assert list(reviewed) == [old]
    old.write_bytes(b"replacement")
    with pytest.raises(ValueError):
        recycle(tmp_path, reviewed, threading.Event())
    assert not sent


def test_redaction(tools):
    assert "example_secret" not in redact("Authorization: Bearer example_secret")
    tools.route("web search password=example_secret")
    assert not tools.review.pending and "example_secret" not in tools.note


def test_stream_frames(qapp):
    transport = JsonTransport()
    transport._active = reply = object()
    transport._cursor = 0
    transport._ended = False
    transport._parts = []
    tokens = []
    transport.token.connect(tokens.append)
    data = '{"message":{"content":"آپ"}}\n{"message":{"content":"!"},"done":true}'.encode()
    for byte in data:
        transport._body.append(byte)
        transport._frames(reply)
    transport._frames(reply, True)
    assert tokens == ["آپ", "!"] and transport._ended


def test_shell_preferences(tools, qapp):
    from pathlib import Path

    import shiboken6

    engine = QQmlApplicationEngine()
    warnings = []
    engine.warnings.connect(lambda errors: warnings.extend(e.toString() for e in errors))
    engine.setInitialProperties({"tools": tools, "assistant": tools.controller})
    engine.load(QUrl.fromLocalFile(str(Path("src/nina/qml/DesktopPanel.qml").resolve())))
    assert engine.rootObjects()
    window = engine.rootObjects()[0]
    tools.route("desktop tools")
    window.setProperty("preferences", True)
    qapp.processEvents()
    tools.option("low_power", True)
    assert tools.options["flags"]["low_power"]
    window.close()
    shiboken6.delete(engine)
    assert not warnings


def test_sse(qapp):
    transport = JsonTransport()
    transport._active = reply = object()
    transport._sse = True
    transport._cursor = 0
    transport._parts = []
    transport._ended = False
    transport._body.extend(b'data: {"choices":[{"delta":{"content":"part"}}]}\n\ndata: [DONE]\n\n')
    transport._frames(reply)
    assert transport._ended and transport._parts == ["part"]


def test_tts_early_playback_and_cancel(qapp):
    from nina.core.controller import AssistantController
    from nina.core.demo import DemoProvider, DemoRecognizer, DemoSynthesizer

    class Chat(DemoProvider):
        token = Signal(str)

        def request(self, text):
            pass

    chat = Chat()
    spoken = []
    tts = DemoSynthesizer()
    tts.speak = spoken.append
    ctl = AssistantController(DemoRecognizer(), chat, tts, init_delay_ms=0)
    ctl.set_voice_availability(real_input=True, real_output=True)
    ctl.start()
    assert wait_for(lambda: ctl.state == "idle")
    ctl.submitText("hi")
    chat.token.emit("Hello. ")
    assert spoken == ["Hello."] and ctl.state == "thinking"
    chat.token.emit("Welcome")
    chat.reply.emit("Hello. Welcome")
    tts.finished.emit()
    assert spoken == ["Hello.", "Welcome"]
    tts.finished.emit()
    assert ctl.state == "idle"
    ctl.submitText("again")
    chat.token.emit("Next. ")
    ctl.cancel()
    chat.token.emit("Late. ")
    assert not ctl.streamText and spoken[-1] == "Next."


def test_daily_partial_service(tools, monkeypatch):
    from nina.integrations import briefing

    monkeypatch.setattr(briefing, "lookup", lambda kind, arg: "Sunny")

    def unavailable(*args):
        raise OSError

    monkeypatch.setattr(briefing, "google", unavailable)
    tools.route("daily brief Sargodha")
    assert tools.review.pending
    tools.approve()
    assert wait_for(lambda: not tools.working)
    assert "Sunny" in tools.note and "Unavailable" in tools.note and "Plan" in tools.note


def test_usage_opt_in(tools, monkeypatch):
    from nina.integrations import workstation

    monkeypatch.setattr(workstation, "foreground_name", lambda: "Editor")
    assert not tools.sample.isActive()
    tools.option("usage_log", True)
    tools.observe()
    assert tools.usage["Editor"] == 5
    tools.option("low_power", True)
    assert tools.sample.interval() == 30000
    tools.option("usage_log", False)
    assert not tools.usage and not tools.sample.isActive()


def test_monitor_change(tools):
    tools.route("monitor 1 help")
    tools.expected_screens = []
    tools.approve()
    assert "changed" in tools.note and not tools.capture.isActive()
