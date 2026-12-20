"""Local audio endpointing. No raw audio leaves the recognition adapter."""

import re
from collections import deque

# 20 ms at 16 kHz, mono signed 16-bit.
FRAME = 640
_TAG = re.compile(
    r"[\[(](?:music|blank_audio|silence|noise|applause|inaudible|laughter)[\])]", re.I
)


def clean_transcript(text):
    text = _TAG.sub("", text).strip(" \t\n\r♪♫")
    # Some Whisper builds repeat the last few tokens up to the decoder limit.
    if re.search(r"(?i)(\b[\w'’-]+(?:[ ,.!?؟۔]+[\w'’-]+){0,11}[ ,.!?؟۔]+)\1{3,}", text[:4096]):
        return ""
    # Restore common split Urdu compounds from the multilingual base model.
    text = re.sub(r"دارال\s*ہو\s*قمت", "دارالحکومت", text)
    text = re.sub(r"(?i)\bdaral\s*ho\s*kumat\b", "دارالحکومت", text)
    text = re.sub(r"^از سلام علیکم", "السلام علیکم", text)
    return text if any(c.isalnum() for c in text) else ""


class Endpoint:
    """Keep a short look-back window and end an utterance on a sustained pause."""

    def __init__(self, pause_frames=22):
        try:
            import webrtcvad
        except ImportError:
            self._vad = None
        else:
            self._vad = webrtcvad.Vad(2)
        self.audio = bytearray()
        self.pending = bytearray()
        self.history = deque(maxlen=10)
        self.started = False
        self.quiet = 0
        self.pause_frames = pause_frames

    def voiced(self, frame):
        if self._vad is not None:
            return self._vad.is_speech(frame, 16000)
        return max(map(abs, memoryview(frame).cast("h"))) > 500

    def feed(self, data):
        self.pending.extend(data)
        while len(self.pending) >= FRAME:
            frame = bytes(self.pending[:FRAME])
            del self.pending[:FRAME]
            self.audio.extend(frame)
            speech = self.voiced(frame)
            self.history.append(speech)
            if not self.started:
                del self.audio[: max(0, len(self.audio) - FRAME * 20)]
                self.started = sum(self.history) >= 7
            if self.started:
                self.quiet = 0 if speech else self.quiet + 1
                if self.quiet >= self.pause_frames:
                    return True
        return False
