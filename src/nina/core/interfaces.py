"""Provider-agnostic service interfaces.

The UI and controller only know these abstractions. Concrete speech
recognition, speech synthesis and AI providers are plugged in behind them,
so no vendor is hard-coded into the application.
"""
from PySide6.QtCore import QObject, Signal


class SpeechRecognizer(QObject):
    """Turns microphone audio into text."""

    partial = Signal(str)  # live caption while the user is speaking
    final = Signal(str)  # final transcript after stop()
    failed = Signal(str)

    def start(self) -> None:
        raise NotImplementedError

    def stop(self) -> None:
        """Stop capture and emit ``final``."""
        raise NotImplementedError

    def cancel(self) -> None:
        raise NotImplementedError


class AIProvider(QObject):
    """Generates a reply for a user request."""

    reply = Signal(str)
    failed = Signal(str)

    def request(self, text: str) -> None:
        raise NotImplementedError

    def cancel(self) -> None:
        raise NotImplementedError

    def test_connection(self) -> bool:
        """Used by the AI Configuration screen (next milestone step)."""
        return True


class SpeechSynthesizer(QObject):
    """Speaks text aloud and reports word-level progress."""

    progress = Signal(int, int)  # words spoken, total words
    level = Signal(float)  # 0..1 output level for the visualization
    finished = Signal()
    failed = Signal(str)

    def speak(self, text: str) -> None:
        raise NotImplementedError

    def pause(self) -> None:
        raise NotImplementedError

    def resume(self) -> None:
        raise NotImplementedError

    def stop(self) -> None:
        raise NotImplementedError

    def set_rate(self, rate: float) -> None:
        """Speaking speed, 1.0 = normal. Providers that cannot change speed may ignore it."""
