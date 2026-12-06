"""Audio device information for status chips and the Voice & Audio settings."""
from PySide6.QtCore import Property, QObject, Signal, Slot
from PySide6.QtMultimedia import QMediaDevices


class AudioDevices(QObject):
    changed = Signal()

    def __init__(self, parent=None):
        super().__init__(parent)
        self._md = QMediaDevices(self)
        self._md.audioInputsChanged.connect(self.changed)
        self._md.audioOutputsChanged.connect(self.changed)

    @Property(str, notify=changed)
    def inputName(self) -> str:
        d = QMediaDevices.defaultAudioInput()
        return d.description() if not d.isNull() else "No microphone"

    @Property(str, notify=changed)
    def outputName(self) -> str:
        d = QMediaDevices.defaultAudioOutput()
        return d.description() if not d.isNull() else "No speaker"

    @Property("QStringList", notify=changed)
    def inputNames(self):
        return [d.description() for d in QMediaDevices.audioInputs()]

    @Property("QStringList", notify=changed)
    def outputNames(self):
        return [d.description() for d in QMediaDevices.audioOutputs()]

    @Slot()
    def refresh(self) -> None:
        self.changed.emit()
