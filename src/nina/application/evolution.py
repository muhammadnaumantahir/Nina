"""One supervised evolution cycle. No host execution or automatic promotion."""

import shutil
import sqlite3
from uuid import uuid4

from PySide6.QtCore import Property, QObject, QProcess, QTimer, QUrl, Signal, Slot

from nina.application.model_selection import (
    desktop_chat_reply,
    desktop_chat_request,
    selected_model,
)
from nina.application.model_transport import JsonTransport
from nina.sps.layers.evolution.modules.self_programming.cycle import (
    LIMIT,
    check,
    instructions,
    summary,
)
from nina.sps.layers.execution.modules.file_operations.patch import diff, local_file
from nina.sps.layers.governance.modules.rollback_controls.checkpoints import Ledger, digest
from nina.sps.layers.verification.modules.sandbox_validation.comparison import (
    command,
    evidence,
    passes,
)


class Evolution(QObject):
    changed = Signal()

    def __init__(self, settings, parent=None):
        super().__init__(parent)
        self.settings = settings
        self.transport = JsonTransport(self)
        self.transport.done.connect(self.generated)
        self.transport.failed.connect(self.stop)
        self.proc = None
        self.timer = QTimer(self, singleShot=True)
        self.timer.timeout.connect(lambda: self.stop("Test timeout. No files changed."))
        self.path = self.test_path = self.pending = self.ledger = None
        self.source = self.tests = self.job = self.output = self.report = self.candidate = ""
        try:
            self.ledger = Ledger(settings.dataFolder)
        except (OSError, sqlite3.Error):
            self.output = "Cannot open checkpoint storage. File changes disabled."
        settings.changed.connect(self.setting)

    def setting(self, key):
        if key.startswith("ai.") and (self.job or self.pending):
            self.stop("Model settings changed. Start again.")

    @Property("QVariantMap", notify=changed)
    def state(self):
        return dict(
            path=str(self.path or ""),
            tests=str(self.test_path or ""),
            busy=bool(self.job),
            output=self.output,
            action=self.pending[0] if self.pending else "",
            undo=bool(self.path and self.ledger and self.ledger.checkpoint(self.path, self.source)),
        )

    def show(self, text):
        self.output = text
        self.changed.emit()

    def stop(self, message):
        self.job = ""
        self.pending = None
        self.transport.cancel()
        self.timer.stop()
        proc, self.proc = self.proc, None
        if proc:
            proc.kill()
            QProcess.startDetached("docker", ["rm", "-f", self.name])
        self.show(message)

    @Slot()
    def cancel(self):
        self.stop("Cancelled. No changes applied.")

    @Slot(QUrl, bool)
    def choose(self, url, tests):
        self.stop("")
        try:
            path, data = local_file(url)
            if tests:
                self.test_path, self.tests = path, data
            else:
                self.path, self.source = path, data
            self.show("Review the selected paths before starting.")
        except (OSError, ValueError) as error:
            if tests:
                self.test_path, self.tests = None, ""
            else:
                self.path, self.source = None, ""
            self.show(str(error))

    def unchanged(self):
        if (
            self.path.read_bytes() != self.source.encode()
            or self.test_path.read_bytes() != self.tests.encode()
        ):
            raise ValueError("Source or tests changed. Reload both files.")

    @Slot(str)
    def start(self, goal):
        if self.job:
            return
        self.pending = None
        self.report = ""
        self.goal = goal.strip()
        self.attempt = 0
        self.candidate = ""
        try:
            if (
                not self.path
                or not self.test_path
                or self.path.samefile(self.test_path)
                or not self.goal
            ):
                raise ValueError(
                    "Select separate Python source and unittest files and enter a goal."
                )
            self.unchanged()
            compile(self.tests, "checks.py", "exec", dont_inherit=True)
            if self.settings.values["ai.providerId"] not in ("ollama", "colibri"):
                raise ValueError("Choose a local model. Source was not sent.")
            self.model = selected_model(self.settings.values, "coding")
            if not self.model:
                raise ValueError("Choose a model first.")
            self.run("baseline", self.source)
        except (OSError, SyntaxError, ValueError, RecursionError) as error:
            self.stop(str(error))

    def build_command(self, name, source):
        return command(name, source, self.tests)

    def run(self, job, source):
        docker = shutil.which("docker")
        if not docker:
            self.stop("Docker required. No host fallback or file changes.")
            return
        self.job = job
        self.name = "nina-" + uuid4().hex
        args, body = self.build_command(self.name, source)
        self.buffer = bytearray()
        proc = self.proc = QProcess(self)
        proc.readyReadStandardOutput.connect(lambda: self.read(proc))
        proc.finished.connect(lambda code, status: self.finished(proc, code))
        proc.errorOccurred.connect(
            lambda error: (
                self.stop("Docker could not start.")
                if self.proc is proc and error == QProcess.FailedToStart
                else None
            )
        )
        self.show(self.report + "\nTesting " + job + " in Docker…")
        self.timer.start(45000)
        proc.start(docker, args)
        proc.write(body)
        proc.closeWriteChannel()

    def read(self, proc):
        if self.proc is proc:
            self.buffer.extend(bytes(proc.readAllStandardOutput()))
            if len(self.buffer) > 100000:
                self.stop("Test output too large.")

    def finished(self, proc, code):
        self.read(proc)
        proc.deleteLater()
        if proc is not self.proc:
            return
        self.proc = None
        self.timer.stop()
        if code:
            detail = bytes(proc.readAllStandardError()).decode(errors="replace")[-1200:]
            self.stop(
                self.report + "\nTest process failed. Check Docker, image and imports.\n" + detail
            )
            return
        try:
            self.scored(evidence(self.buffer))
        except (ValueError, OSError) as error:
            self.stop(str(error))

    def scored(self, result):
        if self.job == "baseline":
            self.baseline = result
            self.report = (
                f"Why · {self.goal}\nWhat · {self.path}\nWhen · Manual request\nHow · {self.model}"
                f"\nTests · {self.test_path}\n" + summary("Original", result)
            )
            self.generate(result["log"])
        elif self.job == "candidate":
            self.report += "\n" + summary(f"Attempt {self.attempt}", result)
            if not passes(self.baseline, result):
                self.generate("Candidate failed or changed test coverage.\n" + result["log"])
                return
            self.unchanged()
            self.job = ""
            self.pending = ("Apply tested change", self.candidate)
            self.report += f"\nSource size · {len(self.source.encode())} → {len(self.candidate.encode())} bytes"
            self.report += f"\nElapsed test delta · {result['ms'] - self.baseline['ms']:+d} ms (single run)"
            self.report += "\nCoverage · " + ", ".join(result["ids"])
            self.report += (
                f"\nTest SHA256 · {digest(self.tests)}\nCandidate SHA256 · {digest(self.candidate)}"
            )
            self.show(self.report + "\n\n" + diff(self.source, self.candidate))

    def generate(self, feedback):
        if self.attempt >= LIMIT:
            self.stop(
                self.report + "\nAttempt limit reached. Source unchanged.\n" + feedback[-1200:]
            )
            return
        self.job = "generate"
        self.attempt += 1
        try:
            route = desktop_chat_request(
                self.settings,
                instructions(self.candidate or self.source, self.goal, self.tests, feedback),
                task="coding",
            )
            self.provider = route.provider
            self.show(self.report + f"\nGenerating attempt {self.attempt} of {LIMIT}…")
            self.transport.request(route.url, route.headers, route.payload, timeout_ms=600000)
        except ValueError as error:
            self.stop(str(error))

    def generated(self, body):
        if self.job != "generate":
            return
        try:
            response = desktop_chat_reply(self.provider, body)
            self.candidate, _ = check(self.source, response)
            if "\r\n" in self.source:
                self.candidate = self.candidate.replace("\r\n", "\n").replace("\n", "\r\n")
            self.run("candidate", self.candidate)
        except (ValueError, SyntaxError, RecursionError) as error:
            self.report += f"\nAttempt {self.attempt} rejected · {error}"
            self.generate(str(error))

    @Slot()
    def rollback(self):
        if self.job or not self.path or not self.ledger:
            return
        row = self.ledger.checkpoint(self.path, self.source)
        if row:
            self.pending = ("Restore original", row[0])
            self.show(row[2] + "\nRollback preview\n" + diff(self.source, row[1]))

    @Slot()
    def confirm(self):
        if self.job or not self.pending or not self.ledger:
            return
        (action, value), self.pending = self.pending, None
        try:
            if action == "Restore original":
                self.source = self.ledger.undo(self.path, self.source, value)
            else:
                self.unchanged()
                self.ledger.commit(self.path, self.source, value, self.report)
                self.source = value
            self.show(self.report + "\n" + action + " completed. Reload the module before use.")
        except (OSError, ValueError, sqlite3.Error) as error:
            self.stop(str(error))
