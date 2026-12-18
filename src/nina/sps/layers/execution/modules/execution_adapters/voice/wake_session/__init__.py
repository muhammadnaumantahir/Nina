"""Session-only hands-free activation using a separate offline recognizer."""

from PySide6.QtCore import QObject, Property, QTimer, Signal, Slot

from nina.sps.layers.cognitive.modules.intent_interpretation.voice.wake_phrase import wake_request
from nina.sps.layers.governance.modules.authorization.voice import can_listen


class WakeSession(QObject):
    changed = Signal()

    def __init__(self, assistant, settings, recognizer, parent=None):
        super().__init__(parent)
        self.assistant, self.settings, self.rec = assistant, settings, recognizer
        self.enabled = False
        self.error = ""
        self.followup = QTimer(self, singleShot=True)
        self.followup.timeout.connect(assistant.stopAndSend)
        self.timer = QTimer(self, singleShot=True)
        self.timer.timeout.connect(self.capture)
        self.end = QTimer(self, singleShot=True)
        if recognizer is not None:
            self.end.timeout.connect(recognizer.stop)
            recognizer.final.connect(self.transcribed)
            recognizer.failed.connect(self.failed)
            assistant.stateChanged.connect(self.sync)
            assistant.mutedChanged.connect(self.sync)
            settings.changed.connect(self.setting_changed)

    @Property(bool, notify=changed)
    def active(self):
        return self.enabled

    @Property(str, notify=changed)
    def message(self):
        return self.error

    def setting_changed(self, key):
        if key.startswith(("ai.", "voice.")):
            self.setActive(False)

    @Slot(bool)
    def setActive(self, value):
        if not value and self.followup.isActive():
            self.followup.stop()
            self.enabled = False
            self.assistant.cancel()
        self.error = ""
        self.enabled = bool(value and self.rec and can_listen(self.assistant, self.settings.values))
        self.sync()
        self.changed.emit()

    def sync(self):
        if self.assistant.state != "listening":
            self.followup.stop()
        self.timer.stop()
        self.end.stop()
        if self.rec is None:
            return
        self.rec.cancel()
        if self.enabled and not can_listen(self.assistant, self.settings.values):
            self.enabled = False
            self.changed.emit()
        if self.enabled and self.assistant.state == "idle":
            self.timer.start(150)

    def capture(self):
        if self.enabled and self.assistant.state == "idle":
            self.rec.set_device_id(self.settings.values["voice.inputDevice"])
            self.end.start(4000)
            self.rec.start()

    def transcribed(self, text):
        if not self.enabled or self.assistant.state != "idle":
            return
        request = wake_request(text)
        if request is None:
            self.sync()
        elif request:
            self.assistant.submitText(request)
        else:
            self.assistant.toggleMicrophone()
            if self.assistant.state == "listening":
                self.followup.start(8000)

    def failed(self, message):
        if message.startswith("No speech was detected"):
            self.sync()
        else:
            self.setActive(False)
            self.error = message
            self.changed.emit()
