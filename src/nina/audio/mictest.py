"""Microphone check for first-launch onboarding.

Wraps a ``LevelMeter`` so the UI can show real input level. When there is no
input device the meter only simulates a signal, so ``live`` is False and the UI
says so instead of pretending the microphone works.
"""
from __future__ import annotations

from PySide6.QtCore import Property, QObject, Signal, Slot

from .level import LevelMeter


class MicTest(QObject):
    levelChanged = Signal()
    stateChanged = Signal()

    def __init__(self, settings=None, meter=None, parent=None):
        super().__init__(parent)
        self._settings = settings  # SettingsController or None; supplies the chosen input device
        self._meter = meter or LevelMeter(self)
        self._meter.level.connect(self._on_level)
        self._level = 0.0
        self._running = False

    def _on_level(self, value: float) -> None:
        self._level = float(value) if self._running else 0.0
        self.levelChanged.emit()

    @Property(float, notify=levelChanged)
    def level(self) -> float:
        return self._level

    @Property(bool, notify=stateChanged)
    def running(self) -> bool:
        return self._running

    @Property(bool, notify=stateChanged)
    def live(self) -> bool:
        """True only while real microphone samples are being measured."""
        return self._running and bool(getattr(self._meter, "live", False))

    @Slot()
    def start(self) -> None:
        if self._settings is not None:
            self._meter.set_device_id(self._settings.values["voice.inputDevice"])
        self._running = True
        self._meter.start()
        self.stateChanged.emit()

    @Slot()
    def stop(self) -> None:
        if not self._running:
            return
        self._running = False
        self._meter.stop()
        self._level = 0.0
        self.levelChanged.emit()
        self.stateChanged.emit()
