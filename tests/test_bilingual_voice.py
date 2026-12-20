from pathlib import Path

import pytest

from nina.sps.layers.cognitive.modules.intent_interpretation.voice.wake_phrase import wake_request


@pytest.mark.parametrize(
    ("speech", "expected"),
    [
        ("Hey, Nina, help me", "help me"),
        ("HEY-NINA!", ""),
        ("Hey Neena, stop.", "stop."),
        ("ہے نینا، کیا حال ہے؟", "کیا حال ہے؟"),
        ("ہیے نینا، رک جاؤ", "رک جاؤ"),
        ("हे नीना, रुको", "रुको"),
        ("[Music]", None),
        ("They said hey Nina yesterday.", None),
        ("Hello Nina", None),
        ("Hey Ninas", None),
        ("Nina", None),
    ],
)
def test_wake_variations(speech, expected):
    assert wake_request(speech) == expected


def test_endpoint_rejects_silence_and_preserves_leading_speech():
    from nina.integrations.speech.local_desktop.endpoint import Endpoint

    vad = Endpoint()
    silence = bytes(640)
    assert not vad.feed(silence * 300)
    assert not vad.started
    assert len(vad.audio) <= 32000
    vad.voiced = lambda frame: frame != silence
    spoken = b"\x22\x11" * 320 * 21
    assert not vad.feed(spoken)
    assert vad.started
    assert not vad.feed(silence * 5)
    assert vad.feed(silence * 30)
    assert spoken in vad.audio


def test_non_speech_is_not_sent_as_a_question():
    from nina.integrations.speech.local_desktop.endpoint import clean_transcript

    for value in ("[Music]", "(silence)", "[BLANK_AUDIO]", "♪ ♪", "...", "[Noise]"):
        assert not clean_transcript(value)
    assert clean_transcript("[Music] Hey Nina!") == "Hey Nina!"
    assert clean_transcript("مجھے پانی چاہیے۔") == "مجھے پانی چاہیے۔"


def test_language_setting_persists(tmp_path):
    from nina.core.settings import SettingsStore

    path = tmp_path / "settings.json"
    prefs = SettingsStore(path)
    assert prefs.get("voice.language") == "auto"
    assert prefs.set("voice.language", "ur")
    assert not prefs.set("voice.language", "bogus")
    assert SettingsStore(path).get("voice.language") == "ur"


def test_short_wake_uses_fast_decode_and_manual_language_is_retained(qapp):
    from nina.integrations.speech.local_desktop.recognition import WhisperRecognizer, _WhisperJob

    rec = WhisperRecognizer(Path("test"), Path("model"))
    rec.set_language("auto")
    rec.set_capture_mode("wake")
    job = _WhisperJob(rec._executable, rec._model, bytes(32000), rec)
    assert job.language == "en"
    rec.set_capture_mode("question")
    rec.set_language("ur")
    job = _WhisperJob(rec._executable, rec._model, bytes(64000), rec)
    assert job.language == "ur"


def test_unusable_repetition_is_rejected():
    from nina.integrations.speech.local_desktop.endpoint import clean_transcript

    assert not clean_transcript("I heard a noise. " * 7)
    assert not clean_transcript("Hello " + "go " * 12)
    assert clean_transcript("السلام علیکم") == "السلام علیکم"


def test_voice_pair_is_all_or_nothing(tmp_path, monkeypatch):
    from nina.integrations.speech.local_desktop.neural import piper_files
    from nina.integrations.speech.local_desktop.piper_worker import MODELS, phrases

    python = tmp_path / "python.exe"
    python.touch()
    monkeypatch.setenv("NINA_PIPER_PYTHON", str(python))
    monkeypatch.setenv("NINA_PIPER_VOICES", str(tmp_path))
    assert not piper_files()
    for name in MODELS.values():
        (tmp_path / name).touch()
        (tmp_path / (name + ".json")).touch()
    assert piper_files() == (python, tmp_path)
    assert [lang for lang, _ in phrases("Hi. آپ کیسے ہیں؟ Great!")] == ["en", "ur", "en"]


def test_worker_failure_and_interrupt_do_not_replay_stale_text(qapp, tmp_path):
    from nina.integrations.speech.local_desktop.neural import NeuralSpeechSynthesizer
    from tests.test_controller import wait_for
    from tests.test_local_speech_adapters import StubEngine

    engine = StubEngine()
    tts = NeuralSpeechSynthesizer(engine, (tmp_path / "missing.exe", tmp_path))
    errors = []
    tts.failed.connect(errors.append)
    tts.speak("ہیلو")
    assert wait_for(lambda: bool(errors))
    assert not engine.said and not tts.text
    tts.speak("Cancel this.")
    tts.stop()
    tts.speak("Current request.")
    assert wait_for(lambda: engine.said == "Current request.")
    tts.stop()
    assert len(errors) == 1 and not tts.text and not tts.worker


def test_voice_triggers_and_followup_budget(qapp, monkeypatch):
    from nina.application.desktop_chat import DesktopChatProvider
    from nina.core.settings import SettingsStore
    from nina.core.settings_controller import SettingsController
    from nina.platform.security.secret_store import InMemorySecretStore

    settings = SettingsController(SettingsStore(), InMemorySecretStore())
    for key, value in {
        "ai.providerId": "ollama",
        "ai.model": "qwen3:1.7b",
        "ai.urduModel": "qwen3.5:4b",
        "voice.followup": True,
        "ai.lowMemory": True,
    }.items():
        assert settings.set(key, value)
    ai = DesktopChatProvider(settings)
    calls, greetings = [], []
    ai.reply.connect(greetings.append)
    monkeypatch.setattr(ai._transport, "request", lambda url, h, payload: calls.append(payload))
    ai.request_voice("السلام علیکم۔")
    assert "وعلیکم" in greetings[0] and not calls
    ai.request_voice("مجھے پھولوں کے بارے میں بتاؤ")
    assert calls[-1]["model"] == "qwen3.5:4b"
    assert "Urdu script" in calls[-1]["messages"][0]["content"]
    assert calls[-1]["keep_alive"] == "90s"
    ai.request_voice("Tell me about turtles.")
    assert calls[-1]["model"] == "qwen3:1.7b"
    settings.set("voice.followup", False)
    ai.request_voice("Tell me about swimming.")
    assert calls[-1]["keep_alive"] == 0
    ai.request("Hi")
    assert calls[-1]["options"]["num_predict"] == 256
    assert calls[-1]["keep_alive"] == 0


def test_interrupt_while_thinking_and_auto_finish(qapp):
    from nina.core.controller import AssistantController
    from nina.core.demo import DemoProvider, DemoRecognizer, DemoSynthesizer

    rec = DemoRecognizer()
    ctl = AssistantController(rec, DemoProvider(), DemoSynthesizer())
    ctl.set_voice_availability(real_input=True, real_output=True)
    ctl._finish_init()
    ctl.submitText("Tell me something.")
    ctl.toggleMicrophone()
    assert ctl.state == "listening" and ctl._clock.isActive()
    rec.final.emit("Different question.")
    assert ctl.state == "thinking" and not ctl._clock.isActive()
    ctl.cancel()
    assert ctl.state == "idle"
