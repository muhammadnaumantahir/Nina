"""Qt bindings for a persistent agenda and in-app notifications."""

import sqlite3
from datetime import datetime
from pathlib import Path

from PySide6.QtCore import Property, QObject, QTimer, Signal, Slot

from nina.sps.layers.cognitive.modules.task_planning.agenda import Agenda
from nina.sps.layers.execution.modules.action_dispatch import TaskDispatcher


class Planner(QObject):
    changed = Signal()
    alertChanged = Signal()

    def __init__(self, folder, parent=None, *, settings=None):
        super().__init__(parent)
        self._alert = {}
        self._error = ""
        self._rows = []
        self._research_folder = folder
        self._research_status = ""
        self._research = None
        self._run_id = None
        self._pending_review = None
        self._pending_revert = None
        self._generating = False
        self._settings = settings
        self._transport = None
        if settings is not None:
            from nina.application.model_transport import JsonTransport

            self._transport = JsonTransport(self)
            self._transport.done.connect(self._generated)
            self._transport.failed.connect(lambda _: self._generation_failed())
            settings.changed.connect(self._setting_changed)
        self.store = None
        try:
            self.store = Agenda(folder)
            self.dispatcher = TaskDispatcher(self.store)
        except (OSError, sqlite3.Error):
            if self.store is not None:
                self.store.db.close()
                self.store = None
            self._error = "Cannot open local task storage."
            return
        if folder and (Path(folder) / "research" / "research-events.sqlite3").exists():
            try:
                self._open_research()
            except (OSError, ValueError, sqlite3.Error):
                self._research_status = "Research evidence could not be restored; generated operations disabled."
        self.timer = QTimer(self)
        self.timer.timeout.connect(self.poll)
        self.timer.start(15000)
        self.refresh()

    @Property("QVariantList", notify=changed)
    def tasks(self):
        return self._rows

    @Property(str, notify=changed)
    def researchStatus(self):
        return self._research_status

    def _open_research(self):
        from nina.sps.runtime.task_research import TaskResearch

        if not self.store or not self._research_folder:
            raise ValueError("Persistent local task storage is required.")
        if self._research is None:
            self._research = TaskResearch(self.dispatcher, Path(self._research_folder) / "research")
        return self._research

    @Property("QVariantMap", notify=changed)
    def priorityResearch(self):
        active = self.dispatcher.registry.resolve("task.prioritize") if self.store else None
        details = self._pending_review["event"]["details"] if self._pending_review else {}
        return {
            "active": bool(active),
            "revision": active.revision_id if active else "",
            "canGenerate": bool(self._run_id and not self._generating and not details and not self._pending_revert),
            "busy": self._generating,
            "review": bool(details) or bool(self._pending_revert),
            "revertReview": bool(self._pending_revert),
            "candidateReview": bool(details),
            "source": details.get("source", ""),
            "checks": details.get("verification", {}).get("checks", {}),
            "statusDelta": (self._pending_revert["status_patch"]["patch"] if self._pending_revert
                            else details.get("status_patch", {}).get("patch", details.get("status_delta", ""))),
        }

    @Slot()
    def prioritize(self):
        if self._generating or self._pending_review or self._pending_revert:
            return
        try:
            research = self._open_research()
            if self._run_id:
                research.lifecycle.cancel(self._run_id)
                self._run_id = None
            event, result = research.request_priority()
            details = event["event"]["details"]
            if details["decision"]["operation"] == "create":
                self._run_id = event["run_id"]
                self._research_status = details["decision"]["reason"] + " Generate a candidate to continue."
            elif result is not None:
                self._rows = self._decorate_feedback(result)
                self._research_status = "Previously approved priority capability executed on saved tasks."
            else:
                self._research_status = details["decision"]["reason"]
        except (ValueError, OSError, sqlite3.Error):
            self._research_status = "Could not safely record the research request."
        self.changed.emit()

    def _decorate_feedback(self, rows):
        if not self._research or not self.priorityResearch["active"]:
            return rows
        from nina.sps.layers.experience.modules.feedback_evidence import (
            importance_preferences, task_reference,
        )
        preferences = importance_preferences(self._research.ledger.records())
        return [{**row, "markedImportant": preferences.get(task_reference(row["id"]), False)}
                for row in rows]

    @Slot(str, bool)
    def feedbackImportance(self, key, important):
        if self._generating or self._pending_review or self._pending_revert:
            return
        try:
            research = self._open_research()
            research.lifecycle.feedback(key, important)
            self._rows = self._decorate_feedback(self.dispatcher.dispatch("task.prioritize"))
            self._research_status = "Importance feedback recorded. Evaluate feedback to consider improvement."
        except (ValueError, OSError, sqlite3.Error):
            self._research_status = "Feedback could not be recorded."
        self.changed.emit()

    @Slot(bool)
    def evaluatePriority(self, repair=False):
        if self._generating or self._pending_review or self._pending_revert:
            return
        try:
            research = self._open_research()
            if self._run_id:
                research.lifecycle.cancel(self._run_id)
                self._run_id = None
            event = research.lifecycle.request_repair() if repair else research.lifecycle.request_improvement()
            decision = event["event"]["details"]["decision"]
            self._research_status = decision["reason"]
            if decision["operation"] in ("improve", "repair"):
                self._run_id = event["run_id"]
                self._research_status += " Generate a candidate to continue."
        except (ValueError, OSError, sqlite3.Error):
            self._research_status = "Evaluation blocked; active logic unchanged."
        self.changed.emit()

    @Slot()
    def generatePriority(self):
        from nina.application.model_selection import desktop_chat_request, selected_model
        from nina.sps.layers.evolution.modules.capability_creation import generation_messages
        from nina.sps.layers.evolution.modules.capability_improvement import improvement_messages

        if not self.priorityResearch["canGenerate"]:
            return
        try:
            if self._settings is None or self._settings.values["ai.providerId"] not in ("ollama", "colibri"):
                raise ValueError("Select a local Ollama or Colibri coding model first.")
            context = self._research.lifecycle.prompt_context(self._run_id)
            messages = improvement_messages(**context) if context else generation_messages()
            route = desktop_chat_request(self._settings, messages, task="coding")
            self._model = selected_model(self._settings.values, "coding")
            self._provider = route.provider
            self._generating = True
            self._research_status = "Generating a bounded priority module with the selected local model…"
            self._transport.request(route.url, route.headers, route.payload, timeout_ms=120000)
        except ValueError as error:
            self._research_status = str(error)
        self.changed.emit()

    def _generated(self, body):
        from nina.application.model_selection import desktop_chat_reply

        if not self._generating:
            return
        self._generating = False
        try:
            answer = desktop_chat_reply(self._provider, body).strip()
            record = self._research.lifecycle.propose(
                self._run_id, answer, provider=self._provider, model=self._model
            )
            if record["event"]["kind"] == "candidate_tested":
                self._pending_review = record
                self._research_status = "Independent restricted-module checks passed. Review before activation."
            else:
                self._run_id = None
                self._research_status = "Candidate rejected by the trusted verifier. Active logic unchanged."
        except (ValueError, OSError, sqlite3.Error):
            self._generation_failed()
            return
        self.changed.emit()

    def _generation_failed(self):
        if self._run_id and self._research:
            try:
                self._research.lifecycle.cancel(self._run_id, "model_failed")
            except (ValueError, OSError, sqlite3.Error):
                pass
        self._run_id = None
        self._generating = False
        self._pending_review = None
        self._research_status = "Local generation failed. Active logic unchanged."
        self.changed.emit()

    def _setting_changed(self, key):
        if key == "ai.lowMemory" and self.store is not None:
            self.dispatcher.set_task_context(constrained=self._settings.values["ai.lowMemory"])
        if key.startswith("ai.") and (self._generating or self._pending_review):
            self.cancelPriority()

    @Slot()
    def cancelPriority(self):
        if self._transport:
            self._transport.cancel()
        try:
            if self._run_id and self._research:
                self._research.lifecycle.cancel(self._run_id)
            self._research_status = "Cancelled. Active logic unchanged."
        except (OSError, ValueError, sqlite3.Error):
            self._research_status = "Cancelled locally; evidence could not be recorded."
        self._run_id = self._pending_review = self._pending_revert = None
        self._generating = False
        self.changed.emit()

    @Slot()
    def approvePriority(self):
        if not self._pending_review:
            return
        try:
            self._research.lifecycle.approve(self._run_id, self._pending_review["event_hash"])
            self._research_status = "Priority capability activated locally. Prioritize tasks again to exercise it."
        except (ValueError, OSError, sqlite3.Error):
            self._research_status = "Activation blocked or evidence unavailable. Review again."
        self._pending_review = self._run_id = None
        self.changed.emit()

    @Slot()
    def reviewRevert(self):
        if not self.store or self._generating or self._pending_review:
            return
        active = self.dispatcher.registry.resolve("task.prioritize")
        if active is None:
            return
        try:
            self._pending_revert = self._open_research().lifecycle.preview_revert(active.revision_id)
            self._research_status = "Review the exact rollback STATUS patch and confirm restoration."
        except (ValueError, OSError, sqlite3.Error):
            self._research_status = "Rollback could not be staged."
        self.changed.emit()

    @Slot()
    def revertPriority(self):
        active = self.dispatcher.registry.resolve("task.prioritize") if self.store else None
        if not active or self._generating or self._pending_review:
            return
        try:
            self._open_research().lifecycle.revert(active.revision_id, self._pending_revert)
            self._pending_revert = None
            self.refresh()
            self._research_status = "Priority revision reverted. Previous checkpoint restored."
        except (ValueError, OSError, sqlite3.Error):
            self._pending_revert = None
            self._research_status = "Revert blocked; review the current active revision."
        self.changed.emit()

    @Property(str, notify=changed)
    def error(self):
        return self._error

    @Property("QVariantMap", notify=alertChanged)
    def alert(self):
        return self._alert

    def poll(self):
        try:
            row = self.dispatcher.dispatch("task.reminder", now=datetime.now())
        except sqlite3.Error:
            self._error = "Cannot check reminders."
            self.changed.emit()
            return
        if row != self._alert:
            self._alert = row
            self.alertChanged.emit()

    def refresh(self):
        try:
            self.dispatcher.set_task_context(constrained=bool(self._settings and self._settings.values["ai.lowMemory"]))
            self._rows = self._decorate_feedback(self.dispatcher.dispatch("task.list"))
            self._error = ""
            self.poll()
        except (sqlite3.Error, ValueError, OSError):
            self._error = "Cannot read local tasks."
        self.changed.emit()

    @Slot(str, str, result=bool)
    def add(self, title, due):
        if not self.store:
            return False
        try:
            self.dispatcher.dispatch("task.create", title=title, due=due)
        except (ValueError, sqlite3.Error) as error:
            self._error = str(error)
            self.changed.emit()
            return False
        self.refresh()
        return True

    @Slot(str, str, str, result=bool)
    def edit(self, key, title, due):
        if not self.store:
            return False
        try:
            self.dispatcher.dispatch("task.edit", key=key, title=title, due=due)
        except (ValueError, sqlite3.Error) as error:
            self._error = str(error)
            self.changed.emit()
            return False
        self.refresh()
        return True

    @Slot(str, str)
    def change(self, key, action):
        if self.store and action in {"complete", "reopen", "dismiss", "remove", "snooze"}:
            try:
                if action == "snooze":
                    self.dispatcher.dispatch("task.snooze", key=key, now=datetime.now())
                else:
                    self.dispatcher.dispatch(f"task.{action}", key=key)
            except sqlite3.Error:
                self._error = "Could not update this task."
                self.changed.emit()
                return
            self.refresh()

    @Slot(str, str, str, str, str, int, result=str)
    def review(self, kind, address, title, body, start, minutes):
        from nina.sps.layers.cognitive.modules.task_planning.agenda.exchange import calendar, mail

        self._pending = None
        try:
            if kind == "Email":
                content = mail(address.strip(), title, body)
                detail = "Open draft for " + address.strip()
            else:
                content = calendar(title, start, minutes, body, address.strip())
                detail = f"Save event · {start} · {minutes} minutes · {address or 'No attendee'}"
            self._pending = (kind, content)
            self._error = ""
            return f"{detail}\n{title}\n{body}"
        except ValueError as error:
            self._error = str(error)
            return ""
        finally:
            self.changed.emit()

    @Slot(str, result=str)
    def confirm(self, destination):
        from pathlib import Path

        from PySide6.QtCore import QUrl
        from PySide6.QtGui import QDesktopServices

        pending = getattr(self, "_pending", None)
        self._pending = None
        if not pending:
            return "Review again first."
        kind, content = pending
        if kind == "Email":
            if not QDesktopServices.openUrl(QUrl.fromEncoded(content.encode())):
                return "No mail app available."
            return "Draft handed to your mail app. Send it there."
        url = QUrl(destination)
        path = Path(url.toLocalFile())
        if not url.isLocalFile() or url.host() or path.suffix.lower() != ".ics":
            return "Choose a new local .ics file."
        try:
            with path.open("xb") as stream:
                stream.write(content.encode())
        except OSError:
            return "Could not save. Choose a new writable file name."
        return "Calendar file saved. Open it to import the event."
