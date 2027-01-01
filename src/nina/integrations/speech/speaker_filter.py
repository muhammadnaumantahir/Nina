"""Optional protected owner filter. Never grants an approval."""

import os
import re
import threading
import time


class SpeakerFilter:
    def __init__(self, profile=None):
        self.lock = threading.Lock()
        self.profile = profile
        self.threshold = .55
        self.samples = []
        self.enrolling = False
        self.generation = object()
        self.confidence = None
        self.blocked = False
        self.echo = ("", 0)
        if profile:
            try:
                self.samples = profile.load()
            except Exception:
                self.blocked = True
        self.extractor = None

    def reset(self, enroll=False):
        if self.profile and not enroll:
            self.profile.delete()
        self.blocked = False
        self.confidence = None
        self.generation = object()
        self.samples = []
        self.enrolling = enroll

    def remember_output(self, text):
        self.echo = (
            " ".join(re.findall(r"\w+", text.lower())),
            time.monotonic() + min(90, 5 + len(text) / 9),
        )

    def echoes(self, text):
        spoken, until = self.echo
        heard = " ".join(re.findall(r"\w+", text.lower()))
        return (
            len(heard.split()) >= 3 and time.monotonic() < until and f" {heard} " in f" {spoken} "
        )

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

    def reduce_noise(self, pcm):
        # Gate quiet frames relative to this recording's noise floor.
        if len(pcm) < 6400:
            return pcm
        import numpy as np

        signal = np.frombuffer(pcm, dtype="<i2").astype(np.float32)
        frames = signal[: len(signal) // 320 * 320].reshape(-1, 320)
        levels = np.sqrt((frames**2).mean(axis=1))
        floor, peak = np.percentile(levels, [15, 95])
        if peak > max(100, floor * 4):
            quiet = levels < max(45, 1.4 * floor)
            quiet[1:] &= levels[:-1] < peak * 0.15
            quiet[:-1] &= levels[1:] < peak * 0.15
            frames[quiet] *= 0.25
        return signal.astype("<i2").tobytes()

    def check(self, pcm):
        if self.blocked:
            return "Profile unavailable. Review or remove Voice ID in Desktop tools."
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
            vec = [float(x / norm) for x in vec]
            if self.enrolling:
                self.samples.append(vec)
                self.enrolling = len(self.samples) < 3
                if not self.enrolling and self.profile:
                    try:
                        self.profile.save(self.samples)
                        return "Owner profile protected and saved."
                    except Exception:
                        return "Could not save profile. Filter active only this session."
                return f"Voice sample {len(self.samples)}/3. " + (
                    "Speak again." if self.enrolling else "Session filter active."
                )
            score = sum(sum(a * b for a, b in zip(v, vec, strict=True)) for v in self.samples) / 3
            self.confidence = score
            return "" if score >= self.threshold else "Speaker did not match."
        except Exception:
            return "Voice filter unavailable. Check model and audio or forget my voice."
