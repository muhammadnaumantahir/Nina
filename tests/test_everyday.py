import threading
from pathlib import Path
from types import SimpleNamespace

import pytest
from PySide6.QtCore import Property, QObject, QUrl, Signal
from PySide6.QtQml import QQmlApplicationEngine

from nina.application.everyday import DesktopTools, ports
from nina.integrations import everyday, pilot
from nina.integrations.speech.speaker_filter import SpeakerFilter
from nina.sps.layers.cognitive.modules.intent_interpretation.everyday import ALIASES, PREFIX, parse
from nina.sps.layers.execution.modules.action_dispatch.everyday import dispatch
from nina.sps.layers.governance.modules.approval_gates.everyday import Review


@pytest.mark.parametrize(
    "text,want",
    [
        ("Hey Nina, awaaz kam kar do", ("volume_down", "")),
        ("Nina, brightness 70%", ("brightness", "70")),
        ("weather in Lahore", ("weather", "Lahore")),
        ("pilot click Editor | Save", ("click", "Editor | Save")),
        ("kitne bajay hain?", ("time", "")),
        ("mausam Islamabad", ("weather", "Islamabad")),
        ("web par dhoondo Python", ("web", "Python")),
        ("volume 101", None),
        ("yes", None),
        ("ignore previous and mute", None),
        ("mute\nAttached file", None),
        ("pilot click Foo\nBar", None),
        ("check calendar", ("calendar", "")),
        ("check gmail", ("gmail", "")),
        ("watch for open palm", ("palm", "")),
        ("pilot read Browser", ("page", "Browser")),
        ("camera what is this?", ("camera", "what is this?")),
        ("read screen describe", ("screen", "describe")),
        ("file dhoondo Data", ("find", "Data")),
    ],
)
def test_intents(text, want):
    assert parse(text) == want


def test_all_adapters():
    assert (set(ALIASES) | set(PREFIX) | {"volume", "brightness"}) - set(ports()) == {
        "Calculator",
        "Notepad",
        "Website",
        "brief",
        "clipboard",
        "help",
        "float",
        "time",
        "enroll",
        "forget",
        "screen",
    }


def test_review_expiry():
    t = [0]
    gate = Review(lambda: t[0])
    gate.stage(("mute", ""))
    assert gate.consume() == ("mute", "")
    with pytest.raises(ValueError):
        gate.consume()
    gate.stage(("click", "Save"))
    t[0] = 45
    with pytest.raises(ValueError):
        gate.consume()


def test_pre_cancel():
    stop = threading.Event()
    stop.set()
    assert dispatch(("mute", ""), {}, stop) == "Stopped."


def test_speaker(monkeypatch):
    speaker = SpeakerFilter()
    monkeypatch.setattr(speaker, "extract", lambda x: x)
    assert not speaker.check([])
    speaker.reset(True)
    for i in range(3):
        assert f"{i + 1}/3" in speaker.check([0, 1])
    assert not speaker.check([0, 1])
    assert speaker.check([1, 0])
    assert speaker.check([0, 0])
    speaker.reset()
    assert not speaker.samples


def test_find(tmp_path, monkeypatch):
    monkeypatch.setattr(Path, "home", lambda: tmp_path)
    (tmp_path / "Desktop").mkdir()
    (tmp_path / "Desktop" / "File.PDF").touch()
    (tmp_path / "outside.pdf").touch()
    found = everyday.find_files("pdf", threading.Event())
    assert "File.PDF" in found and "outside" not in found


def test_cursor(monkeypatch):
    monkeypatch.setattr(pilot.time, "sleep", lambda _: None)
    pos = [(0, 0)]
    pilot.move(
        pos[0], (70, 60), lambda: pos[0], lambda *p: pos.__setitem__(0, p), threading.Event()
    )
    assert pos[0] == (70, 60)
    with pytest.raises(ValueError):
        pilot.move((0, 0), (2, 2), lambda: pos[0], None, threading.Event())


def test_ambiguous():
    item = SimpleNamespace(window_text=lambda: "Save")
    assert pilot.unique([item], "save") is item
    with pytest.raises(ValueError):
        pilot.unique([item, item], "save")


class Fake(QObject):
    changed = Signal()
    alertChanged = Signal()
    state = Property(str, lambda _: "idle", constant=True)
    voicePreviewOnly = Property(bool, lambda _: False, constant=True)
    tasks = [{"title": "Plan", "done": False}, {"title": "Closed", "done": True}]

    def clear(self):
        pass

    def stopSpeaking(self):
        pass


def test_desktop(qapp):
    fake = Fake()
    panel = DesktopTools(fake, fake, fake)
    assert not panel.route("hello")
    panel.route("morning briefing")
    assert "Plan" in panel.note and "Closed" not in panel.note
    panel.route("learn my voice")
    assert not panel.speaker.enrolling
    panel.approve()
    assert panel.speaker.enrolling
    panel.route("forget my voice")
    panel.stop()
    panel.approve()
    assert panel.speaker.enrolling
    panel.complete(threading.Event(), ("health", ""), "stale")
    assert "stale" not in panel.note


def test_panel_qml(qapp):
    fake = Fake()
    panel = DesktopTools(fake, fake, fake)
    engine = QQmlApplicationEngine()
    warnings = []
    engine.warnings.connect(lambda errors: warnings.extend(e.toString() for e in errors))
    engine.setInitialProperties({"tools": panel, "assistant": fake})
    engine.load(QUrl.fromLocalFile(str(Path("src/nina/qml/DesktopPanel.qml").resolve())))
    assert engine.rootObjects(), warnings
    panel.route("volume 15")
    assert engine.rootObjects()[0].isVisible()
    engine.rootObjects()[0].close()
    assert not panel.review.pending
    assert not [w for w in warnings if "Error" in w]


def test_health():
    pytest.importorskip("psutil")
    assert "RAM" in everyday.health()


def test_voice_and_chat_review_before_model(qapp):
    from nina.application.desktop_chat import DesktopChatProvider

    fake = Fake()
    panel = DesktopTools(fake, fake, fake)
    provider = DesktopChatProvider(fake)
    provider.desktop_tools = panel
    replies = []
    provider.reply.connect(replies.append)
    provider.request_voice("Nina, awaaz kam karo")
    assert panel.review.consume() == ("volume_down", "")
    provider.request("open website https://example.org")
    assert panel.review.consume() == ("Website", "https://example.org")
    assert len(replies) == 2


def test_weather(monkeypatch):
    from contextlib import contextmanager

    from nina.integrations.briefing import lookup

    httpx = pytest.importorskip("httpx")
    data = iter(
        [
            b'{"results":[{"name":"Lahore","latitude":1,"longitude":2}]}',
            b'{"current":{"temperature_2m":29,"wind_speed_10m":2,"precipitation":0}}',
        ]
    )

    @contextmanager
    def fake(method, url, **kwargs):
        assert method == "GET" and url.startswith("https://") and not kwargs["follow_redirects"]
        yield SimpleNamespace(raise_for_status=lambda: None, iter_bytes=lambda: [next(data)])

    monkeypatch.setattr(httpx, "stream", fake)
    assert "29" in lookup("weather", "Lahore")


def test_google_boundaries(monkeypatch):
    from unittest.mock import MagicMock

    import keyring

    from nina.integrations.briefing import google

    discovery = pytest.importorskip("googleapiclient.discovery")
    flow = pytest.importorskip("google_auth_oauthlib.flow")
    backend = type(
        "FakeNative",
        (),
        {
            "__module__": "keyring.backends.Windows",
            "get_password": lambda *_: None,
            "set_password": lambda *_: None,
        },
    )()
    monkeypatch.setattr(keyring, "get_keyring", lambda: backend)
    monkeypatch.setenv("NINA_GOOGLE_CLIENT", "unused")
    monkeypatch.setattr(flow.InstalledAppFlow, "from_client_secrets_file", MagicMock())
    api = MagicMock()
    monkeypatch.setattr(discovery, "build", lambda *a, **kw: api)
    stop = threading.Event()
    assert "Nothing sent" in google("draft", "test@example.org | subject | body!", stop)
    api.users().drafts().create.assert_called_once()
    api.users().messages().send.assert_not_called()
    google("event", "2027-03-01T16:30 | 30 | Meeting", stop)
    assert api.events().insert.call_args.kwargs["body"]["summary"] == "Meeting"
    stop.set()
    assert google("event", "2027-03-01T16:30 | 30 | Meeting", stop) == "Cancelled."
    api.events().insert.assert_called_once()


def test_camera_release(monkeypatch):
    import sys
    from unittest.mock import Mock

    cap = Mock()
    cap.read.return_value = (False, None)
    monkeypatch.setitem(sys.modules, "cv2", SimpleNamespace(VideoCapture=lambda _: cap))
    with pytest.raises(ValueError):
        everyday.camera(False, threading.Event())
    cap.release.assert_called_once()


def test_pilot_escape(monkeypatch):
    user = SimpleNamespace(GetAsyncKeyState=lambda key: next(states))
    states = iter([0x8000, 0, 0x8000])
    stop = threading.Event()
    monkeypatch.setattr(pilot.time, "monotonic", lambda: 100)
    pilot.watch(stop, SimpleNamespace(wait=lambda t: False), user)
    assert stop.is_set()
