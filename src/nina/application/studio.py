"""Developer workspace. Every write consumes a reviewed snapshot exactly once."""

import json
import re
import shutil
from uuid import uuid4

from PySide6.QtCore import Property, QObject, QProcess, QTimer, QUrl, Signal, Slot

from nina.sps.layers.execution.modules.file_operations.patch import (
    diff,
    endpoint,
    github_change,
    local_file,
    replace_file,
)
from nina.sps.layers.verification.modules.test_orchestration.container import test_command


class Studio(QObject):
    changed = Signal()
    loaded = Signal(str)

    def __init__(self, parent=None):
        super().__init__(parent)
        self.file = None
        self.original = ""
        self.undo = None
        self.pending = None
        self.output = ""
        self.proc = None
        self.job = ""
        self.container = ""
        self.timer = QTimer(self, singleShot=True)
        self.timer.timeout.connect(self.cancel)
        self.epoch = 0

    @Property("QVariantMap", notify=changed)
    def state(self):
        return dict(
            path=str(self.file or ""),
            busy=bool(self.proc),
            output=self.output,
            action=self.pending[0] if self.pending else "",
            undo=bool(self.undo),
        )

    def report(self, text):
        self.output = text
        self.changed.emit()

    @Slot()
    def invalidate(self):
        self.epoch += 1
        self.pending = None
        self.report("")

    @Slot()
    def closeEditor(self):
        self.file = self.undo = None
        self.original = ""
        self.invalidate()

    @Slot(QUrl)
    def openFile(self, url):
        if self.proc:
            return
        self.invalidate()
        try:
            self.file, self.original = local_file(url)
        except (OSError, ValueError) as error:
            self.report(str(error))
            return
        self.undo = None
        self.loaded.emit(self.original.replace("\r\n", "\n"))
        self.report("Loaded " + str(self.file))

    @Slot(str, str, str, str)
    def review(self, kind, source, repo, path):
        if self.proc:
            return
        self.invalidate()
        try:
            if kind == "Undo" and self.undo:
                old, new = self.undo
                self.pending = ("Undo", new)
                self.report(str(self.file) + "\n" + diff(old, new))
                return
            if not source.strip() or len(source.encode()) > 32000:
                raise ValueError("Provide Python source up to 32 KB.")
            compile(source, "candidate.py", "exec", dont_inherit=True)
            if kind == "Test":
                self.container = "nina-" + uuid4().hex
                self.start("test", "docker", test_command(self.container), source.encode())
                return
            if kind == "GitHub":
                self.remote = endpoint(repo, path)
                self.candidate = source
                self.start(
                    "fetch", "gh", ["api", "--hostname", "github.com", self.remote + "?ref=main"]
                )
                return
            if not self.file:
                raise ValueError("Open a Python file first.")
            if "\r\n" in self.original:
                source = source.replace("\r\n", "\n").replace("\n", "\r\n")
            if source == self.original:
                raise ValueError("No edits to apply.")
            self.pending = ("Apply", source)
            self.report(str(self.file) + "\n" + diff(self.original, source))
        except (ValueError, SyntaxError, RecursionError) as error:
            self.report(str(error))

    @Slot()
    def confirm(self):
        if self.proc or not self.pending:
            return
        (kind, data), self.pending = self.pending, None
        if kind == "Commit to main":
            self.start(
                "commit",
                "gh",
                ["api", "--hostname", "github.com", "--method", "PUT", self.remote, "--input", "-"],
                data,
            )
            return
        try:
            replace_file(self.file, self.original, data)
        except (ValueError, OSError) as error:
            self.report(str(error))
            return
        self.undo = (data, self.original) if kind == "Apply" else None
        self.original = data
        self.loaded.emit(data.replace("\r\n", "\n"))
        self.report("Local file updated.")

    def start(self, job, tool, args, payload=b""):
        program = shutil.which(tool)
        if not program:
            self.report(f"{tool} is not installed or not on PATH.")
            return
        self.job = job
        self.start_epoch = self.epoch
        self.buffer = bytearray()
        proc = self.proc = QProcess(self)
        proc.setProcessChannelMode(
            QProcess.MergedChannels if job == "test" else QProcess.SeparateChannels
        )
        proc.readyReadStandardOutput.connect(lambda: self.read(proc))
        proc.finished.connect(lambda code, status: self.finished(proc, code))
        proc.errorOccurred.connect(
            lambda err: self.finished(proc, 1) if err == QProcess.FailedToStart else None
        )
        self.timer.start(45000)
        self.report("Running " + job + "…")
        proc.start(program, args)
        if payload:
            proc.write(payload)
        proc.closeWriteChannel()

    def read(self, proc):
        if self.proc is not proc:
            return
        self.buffer.extend(bytes(proc.readAllStandardOutput()))
        if len(self.buffer) > 150000:
            self.cancel()

    @Slot()
    def cancel(self):
        proc, self.proc = self.proc, None
        self.timer.stop()
        self.pending = None
        if proc:
            proc.kill()
            proc.finished.connect(proc.deleteLater)
            if self.job == "test":
                QProcess.startDetached("docker", ["rm", "-f", self.container])
        self.report(
            "Stopped. Check GitHub before retrying." if self.job == "commit" else "Cancelled."
        )

    def finished(self, proc, code):
        self.read(proc)
        if self.proc is not proc:
            return
        self.timer.stop()
        self.proc = None
        proc.deleteLater()
        if self.start_epoch != self.epoch:
            self.report("Source changed. Run again.")
            return
        if self.job == "test":
            self.report(
                ("Failed\n" if code else "Passed\n") + self.buffer.decode(errors="replace")[:16000]
            )
        elif code:
            self.report(
                "GitHub request failed. Check gh authentication, permissions, file path and branch."
            )
        else:
            try:
                if self.job == "fetch":
                    changes, data = github_change(self.buffer, self.candidate)
                    self.pending = ("Commit to main", data)
                    self.report("github.com/" + self.remote + " · main\n" + changes)
                else:
                    sha = json.loads(self.buffer)["commit"]["sha"]
                    if not isinstance(sha, str) or not re.fullmatch("[0-9a-f]{40}", sha):
                        raise ValueError("Invalid commit ID.")
                    self.report("GitHub commit " + sha)
            except (ValueError, TypeError, KeyError) as error:
                self.report("Cannot verify GitHub response. " + str(error)[:120])
