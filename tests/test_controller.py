import pytest
from PySide6.QtCore import QCoreApplication, QEventLoop, QTimer

from nina.core.controller import AssistantController
from nina.core.demo import DemoProvider, DemoRecognizer, DemoSynthesizer


@pytest.fixture(scope="module")
def app():
    return QCoreApplication.instance() or QCoreApplication([])


def wait_for(cond, timeout_ms=4000):
    loop = QEventLoop()
    t = QTimer()
    t.setInterval(10)
    t.timeout.connect(lambda: loop.quit() if cond() else None)
    QTimer.singleShot(timeout_ms, loop.quit)
    t.start()
    if not cond():
        loop.exec()
    t.stop()
    return cond()


@pytest.fixture
def ctl(app):
    c = AssistantController(
        DemoRecognizer(word_ms=10),
        DemoProvider(delay_ms=30),
        DemoSynthesizer(word_ms=5),
        init_delay_ms=10,
    )
    c.start()
    assert wait_for(lambda: c.state == "idle")
    return c


def test_initializing_then_idle(app):
    c = AssistantController(DemoRecognizer(), DemoProvider(), DemoSynthesizer(), init_delay_ms=10)
    assert c.state == "initializing"
    c.start()
    assert wait_for(lambda: c.state == "idle")


def test_full_voice_flow(ctl):
    ctl.toggleMicrophone()
    assert ctl.state == "listening"
    assert wait_for(lambda: ctl.partialText != "")
    ctl.stopAndSend()
    assert ctl.state == "thinking"
    assert wait_for(lambda: ctl.state == "speaking")
    assert ctl.replyText and ctl.totalWords > 0
    assert wait_for(lambda: ctl.state == "idle")
    assert ctl.spokenWords == ctl.totalWords


def test_cancel_listening_returns_to_idle(ctl):
    ctl.toggleMicrophone()
    ctl.cancel()
    assert ctl.state == "idle"
    assert ctl.partialText == ""


def test_cancel_thinking(ctl):
    ctl.submitText("hello")
    assert ctl.state == "thinking"
    ctl.cancel()
    assert ctl.state == "idle"


def test_interrupt_goes_back_to_listening(ctl):
    ctl.submitText("hello")
    assert wait_for(lambda: ctl.state == "speaking")
    ctl.interrupt()
    assert ctl.state == "listening"


def test_pause_and_stop_speaking(ctl):
    ctl.submitText("hello")
    assert wait_for(lambda: ctl.state == "speaking")
    ctl.togglePause()
    assert ctl.paused
    ctl.togglePause()
    assert not ctl.paused
    ctl.stopSpeaking()
    assert ctl.state == "idle"


def test_text_input_skips_recognition(ctl):
    ctl.submitText("  plan my week ")
    assert ctl.state == "thinking"
    assert ctl.userText == "plan my week"


def test_empty_text_ignored(ctl):
    ctl.submitText("   ")
    assert ctl.state == "idle"


def test_mute_toggle(ctl):
    ctl.toggleMicrophone()
    ctl.toggleMute()
    assert ctl.muted
    ctl.toggleMute()
    assert not ctl.muted


def test_error_and_dismiss(ctl):
    ctl._rec.failed.emit("Microphone unavailable")
    assert ctl.state == "error"
    assert ctl.errorMessage == "Microphone unavailable"
    ctl.dismissError()
    assert ctl.state == "idle"


def test_elapsed_text_format(ctl):
    ctl._elapsed = 7
    assert ctl.elapsedText == "00:07"
    ctl._elapsed = 75
    assert ctl.elapsedText == "01:15"
