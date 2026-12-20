"""Supervised multi-module evolution with immutable tests and a recovery journal."""

import json
import sqlite3
from pathlib import Path

from PySide6.QtCore import Property, QUrl, Slot

from nina.application.evolution import Evolution
from nina.application.model_selection import (
    desktop_chat_reply,
    desktop_chat_request,
    selected_model,
)
from nina.sps.layers.evolution.modules.self_programming.cycle import LIMIT, summary
from nina.sps.layers.evolution.modules.self_programming.project import (
    instructions,
    is_test,
    linked,
    snapshot,
    validate_files,
)
from nina.sps.layers.evolution.modules.self_programming.project.scope import select
from nina.sps.layers.execution.modules.file_operations.patch import diff
from nina.sps.layers.governance.modules.rollback_controls.checkpoints import digest
from nina.sps.layers.governance.modules.rollback_controls.project_journal import Journal
from nina.sps.layers.verification.modules.sandbox_validation.comparison import passes
from nina.sps.layers.verification.modules.sandbox_validation.project import command


def changes_text(before, after):
    return "\n".join(
        name + "\n" + diff(before.get(name, ""), after.get(name, ""))
        for name in sorted(before.keys() | after.keys())
        if before.get(name) != after.get(name)
    )


def fingerprint(files):
    return digest(json.dumps(files, sort_keys=True, ensure_ascii=False))


class ProjectEvolution(Evolution):
    def __init__(self, settings, parent=None):
        super().__init__(settings, parent)
        self.files = {}
        self.scope = []
        self.revisions = []
        self.selected_revision = 0
        self.candidate_files = {}
        self.journal = None
        try:
            self.journal = Journal(settings.dataFolder)
        except (OSError, sqlite3.Error):
            self.output = "Cannot open project recovery storage."

    @Property("QVariantMap", notify=Evolution.changed)
    def state(self):
        return dict(
            path=str(self.path or ""),
            files=sorted(self.files),
            editable=sorted(k for k in self.files if not is_test(k)),
            scope=self.scope,
            revisions=self.revisions,
            selectedRevision=self.selected_revision,
            busy=bool(self.job),
            output=self.output,
            action=self.pending[0] if self.pending else "",
            undo=bool(self.path and self.journal and self.journal.latest(self.path)),
        )

    @Slot(QUrl)
    def choose_project(self, url):
        self.stop("")
        self.path, self.files, self.scope = None, {}, []
        self.revisions, self.selected_revision = [], 0
        try:
            if not url.isLocalFile() or url.host():
                raise ValueError("Choose a local folder.")
            path = Path(url.toLocalFile())
            if linked(path):
                raise ValueError("Choose a regular project folder.")
            path = path.resolve(strict=True)
            self.files = snapshot(path)
            self.path = path
            self.refresh_history()
            self.show("Review all included files. Other files are outside this experiment.")
        except (OSError, ValueError, sqlite3.Error) as error:
            self.show(str(error))

    def refresh_history(self):
        self.revisions = self.journal.history(self.path) if self.path and self.journal else []

    @Slot(int)
    def show_revision(self, key):
        if self.job or self.pending or not self.path or not self.journal:
            return
        try:
            report = self.journal.report(self.path, key)
            if report:
                self.selected_revision = key
                self.show(report)
        except sqlite3.Error as error:
            self.show(str(error))

    @Slot(QUrl)
    def save_report(self, url):
        if not self.path or not self.journal or not self.selected_revision:
            return
        try:
            if not url.isLocalFile() or url.host():
                raise ValueError("Choose a local report destination.")
            path = Path(url.toLocalFile())
            if path.suffix.lower() != ".txt":
                raise ValueError("Choose a new .txt report file.")
            report = self.journal.report(self.path, self.selected_revision)
            if not report:
                raise ValueError("This revision is no longer available.")
            with path.open("x", encoding="utf-8") as stream:
                stream.write(report)
            self.show("Report saved to " + str(path) + "\n\n" + report)
        except (OSError, ValueError, sqlite3.Error) as error:
            self.show(str(error))

    def unchanged(self):
        if snapshot(self.path) != self.files:
            raise ValueError("Project changed. Reload the folder.")

    @Slot(str)
    @Slot(str, str)
    def start(self, goal, editable=""):
        if self.job:
            return
        self.pending = None
        self.selected_revision = 0
        self.report = ""
        self.attempt = 0
        self.candidate_files = {}
        self.goal = goal.strip()
        try:
            if not self.path or not self.files or not self.goal or not self.journal:
                raise ValueError("Choose a project and goal first. Recovery storage is required.")
            if len(self.goal) > 1000:
                raise ValueError("Limit the goal to 1,000 characters.")
            previous = self.journal.latest(self.path)
            if previous and previous[4] != "applied":
                raise ValueError("Recover the interrupted revision before continuing.")
            self.unchanged()
            self.scope = select(self.files, self.goal, editable)
            if self.settings.values["ai.providerId"] not in ("ollama", "colibri"):
                raise ValueError("Choose a local coding model first.")
            self.model = selected_model(self.settings.values, "coding")
            if not self.model:
                raise ValueError("Choose a local coding model first.")
            self.report = "Editable scope · " + ", ".join(self.scope)
            self.run("baseline", self.files)
        except (OSError, ValueError, sqlite3.Error) as error:
            self.stop(str(error))

    def build_command(self, name, source):
        return command(name, source)

    def scored(self, result):
        if self.job == "baseline":
            self.baseline = result
            self.report = (
                f"Why · {self.goal}\nWhat · {self.path}\nWhen · Manual request\nHow · {self.model}\n"
                + "Editable scope · "
                + ", ".join(self.scope)
                + "\n"
                + summary("Original", result)
            )
            self.generate(result["log"])
        elif self.job == "candidate":
            self.report += "\n" + summary(f"Attempt {self.attempt}", result)
            if not passes(self.baseline, result):
                self.generate("Candidate failed or test IDs changed.\n" + result["log"])
                return
            self.unchanged()
            self.job = ""
            self.pending = ("Apply tested project revision", self.candidate_files)
            self.report += (
                "\nOriginal snapshot SHA256 · "
                + fingerprint(self.files)
                + "\nCandidate snapshot SHA256 · "
                + fingerprint(self.candidate_files)
                + "\nTests · "
                + ", ".join(result["ids"])
                + f"\nElapsed test delta · {result['ms'] - self.baseline['ms']:+d} ms (single run)"
            )
            self.show(self.report + "\n\n" + changes_text(self.files, self.candidate_files))

    def generate(self, feedback):
        if self.attempt >= LIMIT:
            self.stop(
                self.report + "\nAttempt limit reached. Project unchanged.\n" + feedback[-1200:]
            )
            return
        self.job = "generate"
        self.attempt += 1
        try:
            route = desktop_chat_request(
                self.settings,
                instructions(self.files, self.candidate_files, self.goal, feedback, self.scope),
                task="coding",
            )
            self.provider = route.provider
            self.show(self.report + f"\nGenerating project revision {self.attempt} of {LIMIT}…")
            self.transport.request(route.url, route.headers, route.payload, timeout_ms=600000)
        except ValueError as error:
            self.stop(str(error))

    def generated(self, body):
        if self.job != "generate":
            return
        try:
            answer = desktop_chat_reply(self.provider, body)
            self.candidate_files = validate_files(self.files, answer, self.scope)
            self.run("candidate", self.candidate_files)
        except (ValueError, SyntaxError, RecursionError) as error:
            self.report += f"\nAttempt {self.attempt} rejected · {error}"
            self.generate(str(error))

    @Slot()
    def rollback(self):
        if self.job or not self.path or not self.journal:
            return
        self.pending = None
        self.selected_revision = 0
        try:
            row = self.journal.review(self.path)
            if row:
                key, current, before, report = row
                self.pending = ("Restore previous revision", (key, current, before))
                self.show(report + "\nRecovery preview\n" + changes_text(current, before))
        except (OSError, ValueError, sqlite3.Error) as error:
            self.stop(str(error))

    @Slot()
    def confirm(self):
        if self.job or not self.pending or not self.journal:
            return
        action, value = self.pending
        self.pending = None
        try:
            if action == "Restore previous revision":
                self.journal.undo(self.path, *value)
            else:
                self.unchanged()
                self.journal.apply(self.path, self.files, value, self.report, self.scope)
            self.files = snapshot(self.path)
            self.refresh_history()
            self.show(action + " completed. Reload affected modules before using them.")
        except (OSError, ValueError, sqlite3.Error) as error:
            try:
                self.refresh_history()
            except sqlite3.Error:
                self.revisions = []
            self.stop(
                str(error) + "\nIf a write was interrupted, review recovery before continuing."
            )
