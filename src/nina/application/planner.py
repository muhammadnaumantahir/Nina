"""Qt bindings for a persistent agenda and in-app notifications."""

import sqlite3
from datetime import datetime

from PySide6.QtCore import Property, QObject, QTimer, Signal, Slot

from nina.sps.layers.cognitive.modules.task_planning.agenda import Agenda
from nina.sps.layers.execution.modules.action_dispatch import TaskDispatcher


class Planner(QObject):
    changed = Signal()
    alertChanged = Signal()

    def __init__(self, folder, parent=None):
        super().__init__(parent)
        self._alert = {}
        self._error = ""
        self._rows = []
        self._research_folder = folder
        self._research_status = ""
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

    @Slot()
    def prioritize(self):
        from pathlib import Path

        from nina.sps.runtime.task_research import TaskResearch

        if not self.store or not self._research_folder:
            self._research_status = "Persistent local task storage is required for research."
        else:
            try:
                research = TaskResearch(self.dispatcher, Path(self._research_folder) / "research")
                event, _ = research.request_priority()
                details = event["event"]["details"]
                self._research_status = (
                    details["decision"]["reason"] + " Run: " + event["run_id"]
                    + ". Active tasks are unchanged."
                )
            except (ValueError, OSError, sqlite3.Error):
                self._research_status = "Could not safely record the research request."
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
            self._rows = self.dispatcher.dispatch("task.list")
            self._error = ""
            self.poll()
        except sqlite3.Error:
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
