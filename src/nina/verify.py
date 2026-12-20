"""Local readiness and opt-in integration checks. No repository writes or simulated input."""

import argparse
import json
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path
from time import monotonic, sleep
from types import SimpleNamespace

from PySide6.QtCore import QUrl
from PySide6.QtGui import QGuiApplication, QImage

from nina.app import build_settings
from nina.application.evolution import Evolution
from nina.application.project_evolution import ProjectEvolution
from nina.application.research import Research
from nina.application.workspace import Workspace
from nina.integrations.speech.local_desktop import build_local_recognizer, build_local_synthesizer
from nina.sps.layers.cognitive.modules.intent_interpretation.voice.wake_phrase import wake_request
from nina.sps.layers.execution.modules.action_dispatch.desktop.input import windows
from nina.sps.layers.knowledge.modules.snapshot_management.vision import preview_image
from nina.sps.layers.verification.modules.sandbox_validation.comparison import command, evidence

SOURCE = "def add(a, b):\n    return a - b\n"
TESTS = """import unittest
import candidate
class Contract(unittest.TestCase):
    def test_add(self):
        self.assertEqual(candidate.add(3, 2), 5)
    def test_negative(self):
        self.assertEqual(candidate.add(-1, 1), 0)
"""


def wait(done, seconds):
    deadline = monotonic() + seconds
    while not done():
        if monotonic() >= deadline:
            return False
        QGuiApplication.processEvents()
        sleep(0.02)
    return True


def docker_check():
    from uuid import uuid4

    args, body = command("nina-check-" + uuid4().hex, SOURCE.replace("a - b", "a + b"), TESTS)
    run = subprocess.run(["docker", *args], input=body, capture_output=True, timeout=45, check=True)
    result = evidence(run.stdout)
    return result["ok"] and len(result["ids"]) == 2


def evolution_check(settings):
    with tempfile.TemporaryDirectory() as folder:
        local = SimpleNamespace(values=settings.values, changed=settings.changed, dataFolder=folder)
        run = Evolution(local)
        path = Path(folder) / "sample.py"
        tests = Path(folder) / "checks.py"
        path.write_bytes(SOURCE.encode())
        tests.write_bytes(TESTS.encode())
        run.choose(QUrl.fromLocalFile(str(path)), False)
        run.choose(QUrl.fromLocalFile(str(tests)), True)
        run.start("Fix add to return the sum of its arguments.")
        try:
            if not wait(lambda: not run.job, 500) or not run.pending:
                return False
            # Never execute the model output on the host. Only write the disposable fixture.
            if path.read_bytes() != SOURCE.encode() or run.baseline["failed"] == 0:
                return False
            run.confirm()
            if path.read_bytes() == SOURCE.encode():
                return False
            run.rollback()
            run.confirm()
            return path.read_bytes() == SOURCE.encode()
        finally:
            run.cancel()
            if run.ledger:
                run.ledger.db.close()


def project_check(settings):
    from nina.sps.layers.evolution.modules.self_programming.project import snapshot

    with tempfile.TemporaryDirectory() as folder:
        root = Path(folder) / "sample"
        root.mkdir()
        local = SimpleNamespace(values=settings.values, changed=settings.changed, dataFolder=folder)
        run = ProjectEvolution(local)
        package = root / "src" / "sample_math"
        package.mkdir(parents=True)
        checks = root / "tests"
        checks.mkdir()
        (package / "__init__.py").write_bytes(b"")
        (package / "arithmetic.py").write_bytes(SOURCE.encode())
        (package / "service.py").write_bytes(
            b"from .arithmetic import add\ndef total(a, b): return add(a, b)\n"
        )
        (checks / "test_contract.py").write_bytes(
            TESTS.replace("import candidate", "from sample_math import service")
            .replace("candidate.add", "service.total")
            .encode()
        )
        before = snapshot(root)
        run.choose_project(QUrl.fromLocalFile(str(root)))
        run.start(
            "Fix add so total returns a sum. Extract addition into a new helper module in src/sample_math.",
            "src/sample_math/arithmetic.py",
        )
        try:
            if not wait(lambda: not run.job, 1900) or not run.pending:
                return False
            if snapshot(root) != before or not run.baseline["failed"]:
                return False
            # A multi-module change must actually add the requested module.
            if not (run.candidate_files.keys() - before.keys()):
                return False
            run.confirm()
            if snapshot(root) == before:
                return False
            run.rollback()
            run.confirm()
            return snapshot(root) == before
        finally:
            run.cancel()
            if run.journal:
                run.journal.db.close()
            if run.ledger:
                run.ledger.db.close()


def vision_check(settings):
    if settings.values["ai.providerId"] != "ollama":
        return False
    tool = Workspace(settings)
    image = QImage(256, 256, QImage.Format_RGB32)
    image.fill(0xFFFF0000)
    tool.image = preview_image(image)
    tool.analyze("Which solid color is this? Reply with one English word.")
    try:
        return wait(lambda: not tool.busy, 125) and tool.output.lower().strip(" .!\n") == "red"
    finally:
        tool.clear()


def wiki_check(settings):
    with tempfile.TemporaryDirectory() as folder:
        research = Research(
            SimpleNamespace(values=settings.values, changed=settings.changed, dataFolder=folder)
        )
        try:
            research.retrieve("Python programming language", False, False, True)
            return wait(lambda: not research.job, 20) and "curid=" in research.output
        finally:
            research.clear()
            if research.index:
                research.index.db.close()


def embedding_check(settings, model):
    """Use only disposable synthetic documents, never the user's knowledge index."""
    if settings.values["ai.providerId"] != "ollama":
        return False
    with tempfile.TemporaryDirectory() as folder:
        local = SimpleNamespace(values=settings.values, changed=settings.changed, dataFolder=folder)
        research = Research(local)
        try:
            for name, passage in (
                ("transport.txt", "Vehicles travel along roads."),
                ("food.txt", "Pasta is prepared using boiling water."),
            ):
                path = Path(folder) / name
                path.write_text(passage, encoding="utf-8")
                research.update(str(path), False)
            research.retrieve("automobile transport", False, False, False, model)
            return (
                wait(lambda: not research.job, 260)
                and not research.warning
                and research.output.startswith("[1] " + str(Path(folder) / "transport.txt"))
            )
        finally:
            research.clear()
            if research.index:
                research.index.db.close()


def voice_check(rec, speaker, settings):
    if not rec or not speaker:
        return False
    result = []
    rec.set_device_id(settings.values["voice.inputDevice"])
    rec.set_capture_mode("wake")
    if hasattr(speaker, "configure"):
        speaker.configure(settings.values["voice.neural"], settings.values["voice.outputDevice"])
    rec.final.connect(lambda text: result.append(wake_request(text) is not None))
    rec.failed.connect(lambda _: result.append(False))
    print("Say 'Hey Nina' now. Four seconds of local microphone input.", flush=True)
    rec.start()
    wait(lambda: bool(result), 4)
    rec.stop()
    if not wait(lambda: bool(result), 125) or not result[0]:
        rec.cancel()
        return False
    played = []
    speaker.finished.connect(lambda: played.append(True))
    speaker.failed.connect(lambda _: played.append(False))
    speaker.speak("Nina voice check complete.")
    return wait(lambda: bool(played), 10) and played[0]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--live",
        action="store_true",
        help="Test Docker, configured local model, English Wikipedia and read-only GitHub CLI access using fixed samples.",
    )
    parser.add_argument(
        "--voice", action="store_true", help="Record four seconds and speak a confirmation."
    )
    parser.add_argument(
        "--project",
        action="store_true",
        help="Exercise multi-file model repair and recovery on a disposable folder.",
    )
    parser.add_argument(
        "--embedding-model",
        metavar="TAG",
        help="Test an installed local Ollama embedding model using two disposable passages.",
    )
    flags = parser.parse_args()
    app = QGuiApplication([sys.argv[0]])
    app.setApplicationName("Nina")
    app.setOrganizationName("Nina")
    settings = build_settings(app)
    rec = build_local_recognizer(app, saved_model=settings.values["voice.whisperModel"])
    speaker = build_local_synthesizer(app)
    results = {}

    def check(label, fn):
        try:
            state = "PASS" if fn() else "NOT READY"
        except (OSError, ValueError, RuntimeError, subprocess.SubprocessError) as error:
            state = "FAILED (" + type(error).__name__ + ")"
        results[label] = state
        print(f"{label}: {state}", flush=True)

    check("Whisper files", lambda: rec is not None)
    check("Windows SAPI", lambda: speaker is not None)
    check("Windows visible window discovery", lambda: bool(windows()))
    check("Docker CLI", lambda: shutil.which("docker"))
    check("GitHub CLI", lambda: shutil.which("gh"))
    check(
        "Local model selection",
        lambda: (
            settings.values["ai.providerId"] in ("ollama", "colibri")
            and settings.values["ai.model"]
        ),
    )
    if flags.voice:
        check("Wake recognition and playback", lambda: voice_check(rec, speaker, settings))
    if flags.live:
        check("Isolated unittest", docker_check)
        check(
            "GitHub read",
            lambda: (
                json.loads(
                    subprocess.run(
                        ["gh", "api", "--hostname", "github.com", "repos/muhammadnaumantahir/Nina"],
                        capture_output=True,
                        check=True,
                        timeout=20,
                    ).stdout
                ).get("name")
                == "Nina"
            ),
        )
        check("Wikipedia", lambda: wiki_check(settings))
        check("Synthetic vision", lambda: vision_check(settings))
        check("Repair and rollback", lambda: evolution_check(settings))
    if flags.embedding_model:
        check("Local semantic retrieval", lambda: embedding_check(settings, flags.embedding_model))
    if flags.project:
        check("Project evolution and recovery", lambda: project_check(settings))
    return int(any(v != "PASS" for v in results.values()))


if __name__ == "__main__":
    raise SystemExit(main())
