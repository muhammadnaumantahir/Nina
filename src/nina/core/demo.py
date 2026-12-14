"""Scripted demo services so the full voice flow works without any provider.

They simulate the timing of real services. Replace them by implementing the
interfaces in ``nina.core.interfaces`` and passing them to the controller.
"""
import math
from PySide6.QtCore import QTimer

from .interfaces import AIProvider, SpeechRecognizer, SpeechSynthesizer

DEMO_REQUEST = "Can you help me plan my week and set aside time for deep work?"
DEMO_REPLY = (
    "Of course. Here's a simple structure to start with: protect Tuesday and "
    "Thursday mornings for deep work, keep Monday for planning and meetings, "
    "and leave Friday afternoon open for review. Would you like me to turn "
    "that into a checklist?"
)


class DemoRecognizer(SpeechRecognizer):
    def __init__(self, parent=None, word_ms: int = 260, phrase: str = DEMO_REQUEST):
        super().__init__(parent)
        self._words = phrase.split()
        self._n = 0
        self._timer = QTimer(self)
        self._timer.setInterval(word_ms)
        self._timer.timeout.connect(self._tick)

    def start(self) -> None:
        self._n = 0
        self._timer.start()

    def _tick(self) -> None:
        if self._n < len(self._words):
            self._n += 1
            self.partial.emit(" ".join(self._words[: self._n]))
        else:
            self._timer.stop()

    def stop(self) -> None:
        self._timer.stop()
        text = " ".join(self._words[: max(self._n, 1)])
        self.final.emit(text)

    def cancel(self) -> None:
        self._timer.stop()
        self._n = 0


class DemoProvider(AIProvider):
    def __init__(self, parent=None, delay_ms: int = 1600, text: str = DEMO_REPLY):
        super().__init__(parent)
        self._text = text
        self._timer = QTimer(self)
        self._timer.setSingleShot(True)
        self._timer.setInterval(delay_ms)
        self._timer.timeout.connect(lambda: self.reply.emit(self._text))

    def request(self, text: str) -> None:
        self._timer.start()

    def cancel(self) -> None:
        self._timer.stop()


class DemoSynthesizer(SpeechSynthesizer):
    def __init__(self, parent=None, word_ms: int = 230):
        super().__init__(parent)
        self._base_ms = word_ms
        self._total = 0
        self._n = 0
        self._phase = 0.0
        self._paused = False
        self._timer = QTimer(self)
        self._timer.setInterval(word_ms)
        self._timer.timeout.connect(self._tick)
        self._lvl = QTimer(self)
        self._lvl.setInterval(33)
        self._lvl.timeout.connect(self._level)

    def set_rate(self, rate: float) -> None:
        self._timer.setInterval(max(1, round(self._base_ms / max(0.1, rate))))

    def speak(self, text: str) -> None:
        self._total = len(text.split())
        self._n = 0
        self._paused = False
        self.progress.emit(0, self._total)
        self._timer.start()
        self._lvl.start()

    def _tick(self) -> None:
        self._n += 1
        self.progress.emit(self._n, self._total)
        if self._n >= self._total:
            self._halt()
            self.finished.emit()

    def _level(self) -> None:
        self._phase += 0.33
        v = 0.5 + 0.35 * math.sin(self._phase) * math.sin(self._phase * 0.37)
        self.level.emit(max(0.0, min(1.0, v)))

    def _halt(self) -> None:
        self._timer.stop()
        self._lvl.stop()
        self.level.emit(0.0)

    def pause(self) -> None:
        self._paused = True
        self._timer.stop()
        self._lvl.stop()
        self.level.emit(0.0)

    def resume(self) -> None:
        if self._paused:
            self._paused = False
            self._timer.start()
            self._lvl.start()

    def stop(self) -> None:
        self._halt()
