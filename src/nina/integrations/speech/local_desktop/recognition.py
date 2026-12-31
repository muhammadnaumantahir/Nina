"""Microphone capture with one bounded, offline whisper.cpp turn at a time."""

from __future__ import annotations

import math
import sys
import tempfile
import threading
import wave
from array import array
from collections.abc import Callable
from pathlib import Path

from PySide6.QtCore import QCoreApplication, QObject, QProcess, QTimer, Signal, Slot
from PySide6.QtMultimedia import QAudioFormat, QAudioSource

from nina.audio.devices import find_input
from nina.core.interfaces import SpeechRecognizer

# Newer PySide6 exposes distinct QAudio and QtAudio enums. QAudioSource uses QtAudio.
try:
    from PySide6.QtMultimedia import QtAudio as QAudio
except ImportError:
    from PySide6.QtMultimedia import QAudio

from .endpoint import Endpoint, clean_transcript

_TARGET_RATE = 16_000
_MAX_RECORDING_SECONDS = 30
_MAX_TRANSCRIPT_BYTES = 65_536


def wav_pcm(data: bytes, channels: int, rate: int, *, floating: bool = False) -> bytes:
    """Convert native device frames to mono 16 kHz little-endian signed PCM.

    Average source frames in each output interval to smooth downsampling;
    retain the nearest source frame when upsampling a rare lower-rate device.
    """
    if channels < 1 or rate < 1:
        raise ValueError("Invalid format for microphone audio.")
    incoming = array("f" if floating else "h")
    stride = incoming.itemsize * channels
    incoming.frombytes(data[: len(data) - len(data) % stride])
    frame_count = len(incoming) // channels
    if channels == 1 and rate == _TARGET_RATE and not floating:
        output = incoming
    else:
        output = array("h")
        frame_total = (frame_count * _TARGET_RATE) // rate
        for index in range(frame_total):
            start = index * rate // _TARGET_RATE
            stop = min(frame_count, max(start + 1, (index + 1) * rate // _TARGET_RATE))
            chunk = incoming[start * channels : stop * channels]
            if floating:
                safe = sum(value if math.isfinite(value) else 0.0 for value in chunk)
                value = max(-32768, min(32767, int(safe * 32768 / len(chunk))))
            else:
                value = int(sum(chunk) / len(chunk))
            output.append(value)
    if sys.byteorder != "little":
        output.byteswap()
    return output.tobytes()


class _WhisperJob(QObject):
    """Owns one subprocess, its timeout and a private temporary workspace."""

    completed = Signal(str)
    failed = Signal(str)

    def __init__(self, executable: Path, model: Path, pcm: bytes, parent: QObject | None) -> None:
        super().__init__(parent)
        self._executable, self._model, self._pcm = executable, model, pcm
        self.duration = len(pcm) / (2 * _TARGET_RATE)
        mode = getattr(parent, "capture_mode", "manual")
        self.language = getattr(parent, "language", "auto")
        # The wake words are English even when the next question is in Urdu.
        if mode == "interrupt" or (mode == "wake" and self.duration <= 2.15):
            self.language = "en"
        self._workspace: tempfile.TemporaryDirectory | None = None
        self._output: Path | None = None
        self._cancelled = False
        self._done = False
        self._pending_failure = ""
        self._process = QProcess(self)
        self._process.setStandardOutputFile(QProcess.nullDevice())
        self._process.setStandardErrorFile(QProcess.nullDevice())
        self._process.finished.connect(self._finished)
        self._process.errorOccurred.connect(self._process_error)
        self._timer = QTimer(self)
        self._timer.setSingleShot(True)
        self._timer.setInterval(120_000)
        self._timer.timeout.connect(self._timed_out)

    def start(self) -> None:
        try:
            self._workspace = tempfile.TemporaryDirectory(prefix="nina-whisper-")
            folder = Path(self._workspace.name)
            audio = folder / "microphone.wav"
            prefix = folder / "transcript"
            self._output = prefix.with_suffix(".txt")
            with wave.open(str(audio), "wb") as output:
                output.setnchannels(1)
                output.setsampwidth(2)
                output.setframerate(_TARGET_RATE)
                output.writeframes(self._pcm)
        except (OSError, wave.Error):
            self._finish(error="Nina could not prepare the temporary microphone recording.")
            return
        self._pcm = b""
        self._process.setProgram(str(self._executable))
        self._process.setArguments(
            [
                "-m",
                str(self._model),
                "-f",
                str(audio),
                "-l",
                self.language,
                "-t", "3",
                "-bs", "1",
                "-bo", "1",
                "-ac", str(min(1500, max(320, math.ceil(self.duration * 50) + 160))),
                "-otxt",
                "-of",
                str(prefix),
                "-nt",
            ]
        )
        self._timer.start()
        self._process.start()

    def cancel(self, *, shutdown: bool = False) -> None:
        self._cancelled = True
        self._timer.stop()
        if self._process.state() != QProcess.ProcessState.NotRunning:
            self._process.kill()
            if shutdown:
                self._process.waitForFinished(1000)
        else:
            self._finish()

    def _process_error(self, error: QProcess.ProcessError) -> None:
        if error == QProcess.ProcessError.FailedToStart:
            self._finish(error="Nina could not start the configured whisper.cpp executable.")

    def _timed_out(self) -> None:
        self._pending_failure = "Local speech recognition ran out of time."
        if self._process.state() == QProcess.ProcessState.NotRunning:
            self._finish(error=self._pending_failure)
        else:
            self._process.kill()

    def _finished(self, exit_code: int, status: QProcess.ExitStatus) -> None:
        if self._cancelled or self._pending_failure:
            self._finish(error=self._pending_failure)
            return
        if exit_code or status != QProcess.ExitStatus.NormalExit:
            self._finish(error="Local speech recognition failed. Check the executable and model.")
            return
        try:
            if self._output is None:
                raise OSError
            with self._output.open("rb") as transcript:
                content = transcript.read(_MAX_TRANSCRIPT_BYTES + 1)
            if len(content) > _MAX_TRANSCRIPT_BYTES:
                self._finish(error="The local transcription exceeded the output limit.")
                return
            text = clean_transcript(content.decode("utf-8-sig"))
        except (OSError, UnicodeError):
            self._finish(error="whisper.cpp did not produce a readable transcript.")
            return
        self._finish(text, "" if text else "No speech was detected. Please try again.")

    def _finish(self, text: str = "", error: str = "") -> None:
        if self._done:
            return
        self._done = True
        self._timer.stop()
        if self._workspace is not None:
            try:
                self._workspace.cleanup()
            except OSError:
                if not self._cancelled:
                    error = "Nina could not remove a temporary microphone file."
            self._workspace = None
        if not self._cancelled:
            if error:
                self.failed.emit(error)
            elif text:
                self.completed.emit(text)
        self.deleteLater()


class WhisperRecognizer(SpeechRecognizer):
    """Qt microphone input and local, stop-to-transcribe speech recognition."""

    level = Signal(float)
    screened = Signal(object, bytes, str)

    def __init__(
        self,
        executable: Path,
        model: Path,
        parent=None,
        *,
        job_factory: Callable = _WhisperJob,
    ) -> None:
        super().__init__(parent)
        self._executable, self._model = executable, model
        self._screening = None
        self.screened.connect(self._after_screening)
        self._job_factory = job_factory
        self._job = None
        self._source = None
        self._input = None
        self._audio = bytearray()
        self._format = QAudioFormat()
        self._device_id = ""
        self.language = "auto"
        self.capture_mode = "manual"
        self._endpoint = None
        self._endpoint_timer = QTimer(self, singleShot=True)
        self._endpoint_timer.timeout.connect(self.stop)
        self._recording = QTimer(self)
        self._recording.setSingleShot(True)
        self._recording.setInterval(_MAX_RECORDING_SECONDS * 1000)
        self._recording.timeout.connect(self.stop)
        app = QCoreApplication.instance()
        if app is not None:
            app.aboutToQuit.connect(self._shutdown)

    @property
    def busy(self):
        return self._source is not None or self._job is not None or self._screening is not None

    def set_language(self, language):
        self.language = language if language in ("en", "ur") else "auto"

    def set_capture_mode(self, mode):
        self.capture_mode = mode

    def set_device_id(self, value: str) -> None:
        self._device_id = value

    @staticmethod
    def _capture_format(device) -> QAudioFormat | None:
        direct = QAudioFormat()
        direct.setSampleRate(_TARGET_RATE)
        direct.setChannelCount(1)
        direct.setSampleFormat(QAudioFormat.SampleFormat.Int16)
        if device.isFormatSupported(direct):
            return direct
        preferred = device.preferredFormat()
        if (
            1 <= preferred.channelCount() <= 2
            and _TARGET_RATE <= preferred.sampleRate() <= 96_000
            and preferred.sampleFormat()
            in (QAudioFormat.SampleFormat.Int16, QAudioFormat.SampleFormat.Float)
        ):
            return preferred
        return None

    def start(self) -> None:
        self.cancel()
        device = find_input(self._device_id)
        if device.isNull():
            self.failed.emit("No microphone is available.")
            return
        fmt = self._capture_format(device)
        if fmt is None:
            self.failed.emit("The microphone does not offer a supported audio format.")
            return
        self._format = fmt
        if self.capture_mode != "manual":
            self._endpoint = Endpoint(12 if self.capture_mode == "interrupt" else 24)
        source = QAudioSource(device, fmt, self)
        self._source = source
        stream = source.start()
        if stream is None or source.error() != QAudio.Error.NoError:
            self._finish_capture()
            self.failed.emit("Nina could not start the microphone. Check device permissions.")
            return
        self._input = stream
        source.stateChanged.connect(self._audio_state_changed)
        stream.readyRead.connect(self._read_input)
        self._recording.start()

    @Slot()
    def _audio_state_changed(self) -> None:
        # Reading state directly avoids Qt's legacy QAudio::State signal conversion.
        source = self._source
        if source is None or self.sender() is not source:
            return
        if source.state() == QAudio.State.StoppedState:
            if self._source.error() != QAudio.Error.NoError:
                self._finish_capture()
                self._audio.clear()
                self.failed.emit("The microphone stopped before Nina finished recording.")

    def _read_input(self) -> None:
        if self._input is None:
            return
        fmt = self._format
        limit = fmt.bytesForDuration(_MAX_RECORDING_SECONDS * 1_000_000)
        count = min(limit - len(self._audio), self._input.bytesAvailable())
        if count <= 0:
            return
        chunk = bytes(self._input.read(count))
        if self._endpoint is None:
            self._audio.extend(chunk)
        else:
            pcm = wav_pcm(
                chunk, fmt.channelCount(), fmt.sampleRate(),
                floating=fmt.sampleFormat() == QAudioFormat.SampleFormat.Float,
            )
            if self._endpoint.feed(pcm) and not self._endpoint_timer.isActive():
                self._endpoint_timer.start(0)
        floating = fmt.sampleFormat() == QAudioFormat.SampleFormat.Float
        samples = array("f" if floating else "h")
        samples.frombytes(chunk[: min(256, len(chunk)) // samples.itemsize * samples.itemsize])
        if samples:
            scale = 1 if floating else 32768
            mean_square = sum(
                (sample / scale) ** 2 for sample in samples if math.isfinite(sample)
            ) / len(samples)
            self.level.emit(min(1.0, math.sqrt(mean_square) * 5.0))

    def _finish_capture(self) -> None:
        self._recording.stop()
        self._endpoint_timer.stop()
        source, self._source = self._source, None
        self._input = None
        if source is not None:
            source.stop()
            source.deleteLater()
        self.level.emit(0.0)

    def stop(self) -> None:
        if self._source is None:
            return
        self._read_input()
        self._finish_capture()
        fmt = self._format
        endpoint, self._endpoint = self._endpoint, None
        if endpoint is not None:
            if not endpoint.started:
                self.failed.emit("No speech was detected. Please try again.")
                return
            pcm = bytes(endpoint.audio)
        else:
            pcm = wav_pcm(
                self._audio,
                fmt.channelCount(),
                fmt.sampleRate(),
                floating=fmt.sampleFormat() == QAudioFormat.SampleFormat.Float,
            )
        self._audio.clear()
        if len(pcm) < 2 * (_TARGET_RATE // 8):
            self.failed.emit("The recording was too short. Please try again.")
            return
        speaker = getattr(self, "speaker_filter", None)
        if speaker:
            try:
                pcm=speaker.reduce_noise(pcm)
            except ImportError:
                pass
        if speaker and (speaker.enrolling or speaker.samples or speaker.blocked):
            self._screening = token = object()
            def screen():
                message = speaker.check(pcm)
                try:
                    self.screened.emit(token, pcm, message)
                except RuntimeError:
                    pass
            threading.Thread(target=screen, daemon=True).start()
            return
        self._begin_transcription(pcm)

    @Slot(object, bytes, str)
    def _after_screening(self, token, pcm, message):
        if token is not self._screening:
            return
        self._screening = None
        if message:
            self.failed.emit(message)
        else:
            self._begin_transcription(pcm)

    def _begin_transcription(self, pcm: bytes) -> None:
        job = self._job_factory(self._executable, self._model, pcm, self)
        self._job = job
        job.completed.connect(lambda text: self._deliver(job, text, False))
        job.failed.connect(lambda message: self._deliver(job, message, True))
        job.start()

    def _deliver(self, job, value: str, failed: bool) -> None:
        if self._job is not job:
            return
        self._job = None
        speaker = getattr(self,"speaker_filter",None)
        if not failed and speaker and speaker.echoes(value):
            self.failed.emit("No speech was detected. Suppressed playback echo.")
            return
        (self.failed if failed else self.final).emit(value)

    def cancel(self) -> None:
        self._screening = None
        self._finish_capture()
        self._endpoint = None
        self._audio.clear()
        job, self._job = self._job, None
        if job is not None:
            job.cancel()

    def _shutdown(self) -> None:
        self._screening = None
        self._finish_capture()
        self._endpoint = None
        self._audio.clear()
        self._job = None
        for job in self.findChildren(_WhisperJob):
            job.cancel(shutdown=True)
