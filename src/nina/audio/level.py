"""Microphone input level meter (Qt Multimedia).

Reads PCM from the default input device, computes RMS and smooths it with a
fast attack / slower release so the ribbons and waveform don't flicker
(design spec, section 12). Falls back to a gentle simulated signal when no
input device exists, so the UI remains demonstrable on any machine.
"""
import math
import struct

from PySide6.QtCore import QObject, QTimer, Signal
from PySide6.QtMultimedia import QAudioFormat, QAudioSource

ATTACK = 0.55  # per 30 ms tick  (~40 ms)
RELEASE = 0.12  # per 30 ms tick  (~220 ms)


class LevelMeter(QObject):
    level = Signal(float)

    def __init__(self, parent=None):
        super().__init__(parent)
        self._smooth = 0.0
        self._source = None
        self._io = None
        self._phase = 0.0
        self._device_id = ""  # "" = system default
        self._timer = QTimer(self)
        self._timer.setInterval(30)
        self._timer.timeout.connect(self._tick)

    @property
    def live(self) -> bool:
        """True when real microphone samples are being read (False when the level is simulated)."""
        return self._io is not None

    def set_device_id(self, device_id: str) -> None:
        """Choose the input device; takes effect the next time listening starts."""
        self._device_id = device_id

    def start(self) -> None:
        self.stop()
        from .devices import find_input

        device = find_input(self._device_id)
        if not device.isNull():
            fmt = QAudioFormat()
            fmt.setSampleRate(16000)
            fmt.setChannelCount(1)
            fmt.setSampleFormat(QAudioFormat.SampleFormat.Int16)
            if device.isFormatSupported(fmt):
                self._source = QAudioSource(device, fmt, self)
                self._io = self._source.start()
        self._timer.start()

    def stop(self) -> None:
        self._timer.stop()
        if self._source is not None:
            self._source.stop()
            self._source.deleteLater()
        self._source = None
        self._io = None
        self._smooth = 0.0
        self.level.emit(0.0)

    @staticmethod
    def rms(data: bytes) -> float:
        n = len(data) // 2
        if n == 0:
            return 0.0
        samples = struct.unpack(f"<{n}h", data[: n * 2])
        return math.sqrt(sum(s * s for s in samples) / n) / 32768.0

    def _raw_level(self) -> float:
        if self._io is not None:
            data = bytes(self._io.readAll())
            # speech RMS is small; scale into a useful 0..1 range
            return min(1.0, self.rms(data) * 6.0)
        self._phase += 0.35
        return 0.45 + 0.3 * math.sin(self._phase) * math.sin(self._phase * 0.31)

    def _tick(self) -> None:
        raw = self._raw_level()
        k = ATTACK if raw > self._smooth else RELEASE
        self._smooth += (raw - self._smooth) * k
        self.level.emit(self._smooth)
