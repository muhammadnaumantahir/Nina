"""Session-only owner filter. Never grants an approval."""

import os
import threading


class SpeakerFilter:
    def __init__(self):
        self.lock = threading.Lock()
        self.reset()
        self.extractor = None

    def reset(self, enroll=False):
        self.generation = object()
        self.samples = []
        self.enrolling = enroll

    def extract(self, pcm):
        import numpy as np
        import sherpa_onnx as so

        if self.extractor is None:
            cfg = so.SpeakerEmbeddingExtractorConfig(
                model=os.environ["NINA_SPEAKER_MODEL"], num_threads=1
            )
            self.extractor = so.SpeakerEmbeddingExtractor(cfg)
        stream = self.extractor.create_stream()
        stream.accept_waveform(
            sample_rate=16000, waveform=np.frombuffer(pcm, dtype="<i2").astype("float32") / 32768
        )
        stream.input_finished()
        if not self.extractor.is_ready(stream):
            raise ValueError("More audio required.")
        return self.extractor.compute(stream)

    def check(self, pcm):
        if not self.enrolling and not self.samples:
            return ""
        import math

        try:
            generation = self.generation
            with self.lock:
                vec = self.extract(pcm)
            if self.generation is not generation:
                return "Voice profile changed. Try again."
            norm = math.sqrt(sum(x * x for x in vec))
            if not norm or not math.isfinite(norm):
                raise ValueError
            vec = [x / norm for x in vec]
            if self.enrolling:
                self.samples.append(vec)
                self.enrolling = len(self.samples) < 3
                return f"Voice sample {len(self.samples)}/3. " + (
                    "Speak again." if self.enrolling else "Session filter active."
                )
            score = sum(sum(a * b for a, b in zip(v, vec, strict=True)) for v in self.samples) / 3
            return "" if score >= 0.55 else "Speaker did not match."
        except Exception:
            return "Voice filter unavailable. Check model and audio or forget my voice."
