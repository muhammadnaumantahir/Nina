"""Optional local-only desktop voice. Do not download or choose cloud substitutes."""

import os
import shutil
import sys
from pathlib import Path

from nina.core.interfaces import SpeechRecognizer, SpeechSynthesizer

from .recognition import WhisperRecognizer


def speech_files(saved_model=""):
    """Enable when an installed whisper.cpp CLI and local model are configured."""
    binary = os.environ.get("NINA_WHISPER_EXECUTABLE", "").strip() or "whisper-cli"
    model_file = saved_model or os.environ.get("NINA_WHISPER_MODEL", "").strip()
    if not binary or not model_file:
        return None
    program = shutil.which(binary)
    if program is None:
        return None
    try:
        executable = Path(program).resolve(strict=True)
        model = Path(model_file).expanduser().resolve(strict=True)
        if not executable.is_file() or not model.is_file():
            return None
    except (OSError, RuntimeError, ValueError):
        return None
    if sys.platform == "win32" and executable.suffix.lower() != ".exe":
        return None
    return executable, model


def build_local_recognizer(parent=None, *, saved_model="") -> SpeechRecognizer | None:
    files = speech_files(saved_model)
    return WhisperRecognizer(*files, parent) if files else None


def build_local_synthesizer(parent=None) -> SpeechSynthesizer | None:
    """Use configured local Piper voices with a Windows SAPI fallback."""
    if sys.platform != "win32":
        return None
    try:
        from PySide6.QtTextToSpeech import QTextToSpeech, QVoice

        from .synthesis import SystemSpeechSynthesizer
    except ImportError:
        return None
    if "sapi" not in QTextToSpeech.availableEngines():
        return None
    engine = QTextToSpeech("sapi")
    if engine.state() == QTextToSpeech.State.Error:
        engine.deleteLater()
        return None
    # Select a voice for Nina only, leaving the Windows default untouched.
    if engine.voice().gender() != QVoice.Gender.Female:
        for voice in engine.availableVoices():
            if voice.gender() == QVoice.Gender.Female:
                engine.setVoice(voice)
                break
    from .neural import NeuralSpeechSynthesizer, piper_files

    files = piper_files()
    if files:
        return NeuralSpeechSynthesizer(engine, files, parent)
    return SystemSpeechSynthesizer(engine, parent)


__all__ = ["build_local_recognizer", "build_local_synthesizer"]
