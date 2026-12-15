"""Optional local-only desktop voice. Do not download or choose cloud substitutes."""

import os
import shutil
import sys
from pathlib import Path

from nina.core.interfaces import SpeechRecognizer, SpeechSynthesizer

from .recognition import WhisperRecognizer


def build_local_recognizer(parent=None) -> SpeechRecognizer | None:
    """Enable when an installed whisper.cpp CLI and local model are configured."""
    binary = os.environ.get("NINA_WHISPER_EXECUTABLE", "").strip()
    model_file = os.environ.get("NINA_WHISPER_MODEL", "").strip()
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
    except (OSError, RuntimeError):
        return None
    if sys.platform == "win32" and executable.suffix.lower() != ".exe":
        return None
    return WhisperRecognizer(executable, model, parent)


def build_local_synthesizer(parent=None) -> SpeechSynthesizer | None:
    """Use installed Windows SAPI voices only; return None elsewhere."""
    if sys.platform != "win32":
        return None
    try:
        from PySide6.QtTextToSpeech import QTextToSpeech

        from .synthesis import SystemSpeechSynthesizer
    except ImportError:
        return None
    if "sapi" not in QTextToSpeech.availableEngines():
        return None
    engine = QTextToSpeech("sapi")
    if engine.state() == QTextToSpeech.State.Error:
        engine.deleteLater()
        return None
    return SystemSpeechSynthesizer(engine, parent)


__all__ = ["build_local_recognizer", "build_local_synthesizer"]
