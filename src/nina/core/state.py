"""Assistant states shown in the UI (see design spec, section 10)."""
from enum import Enum


class State(str, Enum):
    INITIALIZING = "initializing"
    IDLE = "idle"
    LISTENING = "listening"
    THINKING = "thinking"
    SPEAKING = "speaking"
    ERROR = "error"
    DISCONNECTED = "disconnected"
