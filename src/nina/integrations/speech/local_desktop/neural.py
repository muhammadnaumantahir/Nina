"""Local neural playback with a bounded, cancellable, reusable Piper subprocess."""

import json
import os
import struct
from collections import deque
from pathlib import Path

from PySide6.QtCore import QBuffer, QCoreApplication, QIODevice, QProcess, QTimer
from PySide6.QtMultimedia import QAudioFormat, QAudioSink, QMediaDevices

from .piper_worker import MODELS, phrases
from .recognition import QAudio
from .synthesis import SystemSpeechSynthesizer

_MAX_BYTES = 16 * 1024 * 1024


def piper_files():
    """Use only an explicitly configured interpreter and complete local voice pairs."""
    python = Path(os.environ.get("NINA_PIPER_PYTHON", ""))
    folder = Path(os.environ.get("NINA_PIPER_VOICES", ""))
    if not (python.is_absolute() and folder.is_absolute() and python.is_file()):
        return None
    if not all(
        (folder / (name + suffix)).is_file() for name in MODELS.values() for suffix in ("", ".json")
    ):
        return None
    return python, folder


def audio_format():
    fmt = QAudioFormat()
    fmt.setSampleRate(22050)
    fmt.setChannelCount(1)
    fmt.setSampleFormat(QAudioFormat.SampleFormat.Int16)
    return fmt


class NeuralSpeechSynthesizer(SystemSpeechSynthesizer):
    def __init__(self, engine, files, parent=None):
        super().__init__(engine, parent)
        self.python, self.folder = files
        self.enabled, self.device_id, self.rate = True, "", 1.0
        self.worker = self.sink = self.buffer = None
        self.data = bytearray()
        self.queue = deque()
        self.text = ""
        self.poll = QTimer(self, interval=30)
        self.poll.timeout.connect(self._play_next)
        self.timeout = QTimer(self, singleShot=True, interval=30000)
        self.timeout.timeout.connect(self._failure)
        self.idle = QTimer(self, singleShot=True, interval=90000)
        self.idle.timeout.connect(self._retire)
        QCoreApplication.instance().aboutToQuit.connect(self._shutdown)

    @property
    def description(self):
        return "Piper · Lessac / Aegis" if self.enabled else "Windows SAPI"

    def configure(self, enabled, device):
        self.enabled, self.device_id = enabled, device

    def set_rate(self, rate):
        self.rate = float(rate)
        super().set_rate(rate)

    def prepare(self):
        """Overlap importing Piper with local inference. Do not open the speaker."""
        if self.enabled and self.worker is None:
            self._start_worker()
            self.idle.start()

    def _start_worker(self):
        worker = self.worker = QProcess(self)
        worker.setStandardErrorFile(QProcess.nullDevice())
        worker.readyReadStandardOutput.connect(self._read)
        worker.finished.connect(self._exited)
        worker.errorOccurred.connect(self._error)
        worker.start(
            str(self.python),
            [
                "-I",
                "-u",
                str(Path(__file__).with_name("piper_worker.py")),
                str(self.folder),
            ],
        )

    def _error(self, error):
        if self.sender() is self.worker and error == QProcess.ProcessError.FailedToStart:
            self._failure()

    def _exited(self):
        if self.sender() is self.worker:
            self._failure()

    def _retire(self):
        worker, self.worker = self.worker, None
        if worker is not None:
            if worker.state() != QProcess.ProcessState.NotRunning:
                worker.finished.connect(worker.deleteLater)
                worker.kill()
            else:
                worker.deleteLater()

    def _shutdown(self):
        self.stop()
        self._retire()
        for worker in self.findChildren(QProcess):
            worker.waitForFinished(1000)

    def speak(self, text):
        if not self.enabled:
            super().speak(text)
            return
        self.stop()
        if not any(phrases(text)):
            self.finished.emit()
            return
        self.idle.stop()
        self.text, self.done, self.paused = text, False, False
        self.received = self.played = 0
        self._total = len(text.split())
        self.progress.emit(0, self._total)
        if self.worker is None:
            self._start_worker()
        self.timeout.start()
        request = json.dumps({"text": text, "rate": self.rate}) + "\n"
        if self.worker is None or self.worker.write(request.encode()) < 0:
            self._failure()

    def _read(self):
        if self.sender() is not self.worker or not self.text:
            return
        self.data.extend(bytes(self.worker.readAllStandardOutput()))
        while len(self.data) >= 4:
            size = struct.unpack_from("<I", self.data)[0]
            if size % 2 or self.received + size > _MAX_BYTES:
                self._failure()
                return
            if len(self.data) < size + 4:
                break
            if not size:
                self.done = True
                self.data.clear()
                self.timeout.stop()
                break
            self.received += size
            self.queue.append(bytes(self.data[4 : 4 + size]))
            del self.data[: 4 + size]
            self.timeout.start()
        self._play_next()

    def _play_next(self):
        if not self.text or self.paused:
            return
        if self.sink is not None:
            state = self.sink.state()
            if state == QAudio.State.StoppedState:
                self._failure()
                return
            if state != QAudio.State.IdleState:
                return
            self.played += self.buffer.size()
            self._close_sink()
        if self.queue:
            device = QMediaDevices.defaultAudioOutput()
            if self.device_id:
                device = next(
                    (
                        d
                        for d in QMediaDevices.audioOutputs()
                        if bytes(d.id()).decode("utf8", "ignore") == self.device_id
                    ),
                    device,
                )
            fmt = audio_format()
            if device.isNull() or not device.isFormatSupported(fmt):
                self._failure()
                return
            self.buffer = QBuffer(self)
            self.buffer.setData(self.queue.popleft())
            self.buffer.open(QIODevice.OpenModeFlag.ReadOnly)
            self.sink = QAudioSink(device, fmt, self)
            self.sink.start(self.buffer)
            self.poll.start()
            if self.done:
                self.progress.emit(self._total * self.played // self.received, self._total)
        elif self.done:
            if not self.played:
                self._failure()
                return
            self.text = ""
            self.idle.start()
            self.progress.emit(self._total, self._total)
            self.finished.emit()

    def _close_sink(self):
        self.poll.stop()
        if self.sink is not None:
            self.sink.reset()
            self.sink.deleteLater()
            self.buffer.close()
            self.buffer.deleteLater()
            self.buffer = self.sink = None

    def _failure(self):
        text = self.text
        fallback = (
            text
            and not self.played
            and self.sink is None
            and not self.paused
            and all(lang == "en" for lang, _ in phrases(text))
        )
        self._retire()
        if not text:
            return
        self.stop()
        if fallback:
            super().speak(text)
        else:
            self.failed.emit("Local voice playback failed. Check Piper, voice files and speaker.")

    def pause(self):
        if not self.text:
            super().pause()
            return
        self.paused = True
        if self.sink is not None:
            self.sink.suspend()

    def resume(self):
        if not self.text:
            super().resume()
            return
        self.paused = False
        if self.sink is not None:
            self.sink.resume()
        self._play_next()

    def stop(self):
        if self.text:
            self.timeout.stop()
            if not self.done:
                self._retire()
            else:
                self.idle.start()
            self._close_sink()
            self.data.clear()
            self.queue.clear()
            self.text = ""
        super().stop()
