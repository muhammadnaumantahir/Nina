"""Optional local Piper subprocess. JSON in, length-prefixed 22.05 kHz PCM out."""

import json
import os
import re
import struct
import sys
import textwrap
from pathlib import Path

MODELS = {"ur": "ur_PK-aegis_female-medium.onnx", "en": "en_US-lessac-medium.onnx"}


def phrases(text):
    # Keep ordinary loan words in context. Don't feed entire English sentences to Urdu.
    for sentence in re.split(r"(?<=[.!?۔؟])\s+|\n+", text):
        for part in textwrap.wrap(sentence, 180):
            if not any(c.isalnum() for c in part):
                continue
            yield "ur" if re.search(r"[\u0620-\u06ff]", part) else "en", part


def serve(folder):
    os.environ["OMP_NUM_THREADS"] = "2"
    from piper_tts import PiperVoice, SynthesisConfig

    voices = {}
    for line in sys.stdin.buffer:
        request = json.loads(line)
        speed = max(0.5, min(2, float(request["rate"])))
        config = SynthesisConfig(length_scale=1.0 / speed)
        for lang, phrase in phrases(request["text"]):
            if lang not in voices:
                voices[lang] = PiperVoice.load(folder / MODELS[lang])
            for chunk in voices[lang].synthesize(phrase, syn_config=config):
                if (chunk.sample_rate, chunk.sample_width, chunk.sample_channels) != (22050, 2, 1):
                    raise ValueError("Unexpected voice format")
                data = chunk.audio_int16_bytes
                if data:
                    sys.stdout.buffer.write(struct.pack("<I", len(data)) + data)
                    sys.stdout.buffer.flush()
        sys.stdout.buffer.write(bytes(4))
        sys.stdout.buffer.flush()


if __name__ == "__main__":
    serve(Path(sys.argv[1]))
