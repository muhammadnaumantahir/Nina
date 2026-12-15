"""Genuine speech playback using an explicitly selected offline system engine."""

from PySide6.QtTextToSpeech import QTextToSpeech

from nina.core.interfaces import SpeechSynthesizer


class SystemSpeechSynthesizer(SpeechSynthesizer):
    def __init__(self, engine: QTextToSpeech, parent=None):
        super().__init__(parent)
        self._engine = engine
        self._engine.setParent(self)
        self._active = False
        self._total = 0
        self._word_offsets: set[int] = set()
        self._engine.stateChanged.connect(self._state_changed)
        self._engine.sayingWord.connect(self._saying_word)

    def speak(self, text: str) -> None:
        self.stop()
        self._word_offsets.clear()
        self._total = len(text.split())
        if self._total == 0:
            self.finished.emit()
            return
        self._active = True
        self.progress.emit(0, self._total)
        self._engine.say(text)

    def _state_changed(self, state: QTextToSpeech.State) -> None:
        if not self._active:
            return
        if state == QTextToSpeech.State.Ready:
            self._active = False
            self.progress.emit(self._total, self._total)
            self.finished.emit()
        elif state == QTextToSpeech.State.Error:
            self._active = False
            self.failed.emit("The offline Windows speech engine could not play the reply.")

    def _saying_word(self, _word: str, _utterance: int, start: int, _length: int) -> None:
        if self._active and start not in self._word_offsets:
            self._word_offsets.add(start)
            self.progress.emit(min(self._total, len(self._word_offsets)), self._total)

    def pause(self) -> None:
        if self._active:
            self._engine.pause()

    def resume(self) -> None:
        if self._active:
            self._engine.resume()

    def stop(self) -> None:
        self._active = False
        self._engine.stop()

    def set_rate(self, rate: float) -> None:
        self._engine.setRate(max(-1.0, min(1.0, float(rate) - 1.0)))
