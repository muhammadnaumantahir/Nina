import struct
import sys
from pathlib import Path

import pytest
from PySide6.QtCore import QObject, Signal
from PySide6.QtTextToSpeech import QTextToSpeech

from nina.integrations.speech.local_desktop import (
    build_local_recognizer,
    build_local_synthesizer,
)
from nina.integrations.speech.local_desktop.recognition import (
    WhisperRecognizer,
    _WhisperJob,
    wav_pcm,
)
from nina.integrations.speech.local_desktop.synthesis import SystemSpeechSynthesizer
from tests.test_controller import wait_for


def test_running_nina_without_local_speech_files_leaves_recognizer_unavailable(monkeypatch):
    monkeypatch.delenv("NINA_WHISPER_EXECUTABLE", raising=False)
    monkeypatch.delenv("NINA_WHISPER_MODEL", raising=False)
    assert build_local_recognizer() is None
    monkeypatch.setenv("NINA_WHISPER_EXECUTABLE", "missing-nina-test-program")
    monkeypatch.setenv("NINA_WHISPER_MODEL", "missing-nina-test-model")
    assert build_local_recognizer() is None


def test_native_int16_stereo_48k_is_downmixed_and_resampled():
    # First three 48 kHz frames average to 600; next three average to -600.
    pcm = struct.pack("=12h", 300, 900, 600, 600, 900, 300, -300, -900, -600, -600, -900, -300)
    assert struct.unpack("<2h", wav_pcm(pcm, channels=2, rate=48000)) == (600, -600)


class StubJob(QObject):
    completed = Signal(str)
    failed = Signal(str)

    def __init__(self, executable, model, pcm, parent):
        super().__init__(parent)
        assert executable == Path("/local/whisper-cli")
        assert model == Path("/local/model.bin")
        assert pcm
        self.cancelled = False

    def start(self):
        pass

    def cancel(self):
        self.cancelled = True


def test_cancel_discards_old_whisper_completion_and_current_job_can_finish(qapp):
    recognizer = WhisperRecognizer(
        Path("/local/whisper-cli"), Path("/local/model.bin"), job_factory=StubJob
    )
    seen = []
    recognizer.final.connect(seen.append)
    pcm = b"\x20\x00" * 4000
    recognizer._begin_transcription(pcm)
    old = recognizer._job
    recognizer.cancel()
    assert old.cancelled
    recognizer._begin_transcription(pcm)
    current = recognizer._job
    old.completed.emit("ignored")
    current.completed.emit("local result")
    assert seen == ["local result"]


class StubEngine(QObject):
    stateChanged = Signal(object)
    sayingWord = Signal(str, int, int, int)

    def __init__(self):
        super().__init__()
        self.said = ""
        self.rate = None

    def say(self, text):
        self.said = text
        self.stateChanged.emit(QTextToSpeech.State.Speaking)

    def stop(self, *_):
        self.stateChanged.emit(QTextToSpeech.State.Ready)

    def setRate(self, rate):
        self.rate = rate


def test_tts_finishes_once_from_actual_engine_and_manual_stop_does_not_finish(qapp):
    engine = StubEngine()
    adapter = SystemSpeechSynthesizer(engine)
    progress, finished = [], []
    adapter.progress.connect(lambda spoken, total: progress.append((spoken, total)))
    adapter.finished.connect(lambda: finished.append(True))
    adapter.set_rate(1.25)
    assert engine.rate == 0.25
    adapter.speak("Hello Nina")
    assert engine.said == "Hello Nina"
    engine.sayingWord.emit("Hello", 0, 0, 5)
    engine.stateChanged.emit(QTextToSpeech.State.Ready)
    assert progress == [(0, 2), (1, 2), (2, 2)]
    adapter.speak("Cancelled")
    adapter.stop()
    assert finished == [True]


def test_no_fallback_to_unapproved_speech_engine(qapp, monkeypatch):
    import nina.integrations.speech.local_desktop as factory

    monkeypatch.setattr(factory.sys, "platform", "linux")
    assert build_local_synthesizer() is None


def use_python_fixture(job, monkeypatch):
    # Launch a real QProcess on Windows as well as POSIX, without shell associations.
    process = job._process
    start = process.start

    def launch():
        process.setArguments(["-I", process.program(), *process.arguments()])
        process.setProgram(sys.executable)
        start()

    monkeypatch.setattr(process, "start", launch)


def test_qprocess_sends_mono_wave_and_cleans_workspace(tmp_path, qapp, monkeypatch):
    program = tmp_path / "whisper fixture"
    program.write_text(
        f"#!{sys.executable}\n"
        "import pathlib, sys, wave\n"
        "args = sys.argv[1:]\n"
        "arg = lambda flag: args[args.index(flag)+1]\n"
        "assert pathlib.Path(arg('-m')).name == 'local model.bin'\n"
        "assert arg('-l') == 'auto'\n"
        "with wave.open(arg('-f'), 'rb') as data:\n"
        "    assert data.getsampwidth() == 2\n"
        "    assert data.getframerate() == 16000\n"
        "    assert data.getnchannels() == 1\n"
        "    assert data.getnframes() == 4000\n"
        "pathlib.Path(arg('-of') + '.txt').write_text('Sample local words', encoding='utf-8')\n",
        encoding="utf-8",
    )
    seen, errors = [], []
    job = _WhisperJob(program, tmp_path / "local model.bin", b"\x20\x00" * 4000, None)
    job.completed.connect(seen.append)
    job.failed.connect(errors.append)
    use_python_fixture(job, monkeypatch)
    job.start()
    workspace = Path(job._workspace.name)
    assert wait_for(lambda: bool(seen or errors))
    assert seen == ["Sample local words"] and errors == []
    assert not workspace.exists()


def test_qprocess_cancel_terminates_and_cleans_without_emitting(tmp_path, qapp, monkeypatch):
    program = tmp_path / "slow fixture"
    program.write_text(
        f"#!{sys.executable}\nimport time\ntime.sleep(10)\n",
        encoding="utf-8",
    )
    events = []
    job = _WhisperJob(program, tmp_path / "unused.bin", b"\x20\x00" * 4000, None)
    job.completed.connect(events.append)
    job.failed.connect(events.append)
    use_python_fixture(job, monkeypatch)
    job.start()
    workspace = Path(job._workspace.name)
    assert wait_for(lambda: job._process.processId() != 0)
    job.cancel()
    assert wait_for(lambda: not workspace.exists())
    assert events == []


def test_recognizer_uses_audio_source_enums(qapp):
    from PySide6.QtMultimedia import QAudioSource

    from nina.integrations.speech.local_desktop import recognition

    source = QAudioSource()
    assert type(source.error()) is recognition.QAudio.Error
    assert type(source.state()) is recognition.QAudio.State


@pytest.mark.skipif(sys.platform != "win32", reason="Requires Windows SAPI")
def test_nina_uses_a_female_voice_when_installed(qapp):
    from PySide6.QtTextToSpeech import QVoice

    if "sapi" not in QTextToSpeech.availableEngines():
        pytest.skip("SAPI unavailable")
    engine = QTextToSpeech("sapi")
    if not any(v.gender() == QVoice.Gender.Female for v in engine.availableVoices()):
        pytest.skip("No female voice installed for this locale")
    speaker = build_local_synthesizer()
    assert speaker._engine.voice().gender() == QVoice.Gender.Female
