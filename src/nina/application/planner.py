"""Qt bindings for a persistent agenda and in-app notifications."""

import sqlite3
from datetime import datetime

from PySide6.QtCore import Property, QObject, QTimer, Signal, Slot

from nina.sps.layers.cognitive.modules.task_planning.agenda import Agenda


class Planner(QObject):
    changed = Signal()
    alertChanged = Signal()

    def __init__(self, folder, parent=None):
        super().__init__(parent)
        self._alert = {}
        self._error = ""
        self._rows = []
        self.store = None
        try:
            self.store = Agenda(folder)
        except (OSError, sqlite3.Error):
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
    def error(self):
        return self._error

    @Property("QVariantMap", notify=alertChanged)
    def alert(self):
        return self._alert

    def poll(self):
        try:
            row = self.store.next_alert(datetime.now())
        except sqlite3.Error:
            self._error = "Cannot check reminders."
            self.changed.emit()
            return
        if row != self._alert:
            self._alert = row
            self.alertChanged.emit()

    def refresh(self):
        try:
            self._rows = self.store.rows()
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
            self.store.add(title, due)
        except (ValueError, sqlite3.Error) as error:
            self._error = str(error)
            self.changed.emit()
            return False
        self.refresh()
        return True

    @Slot(str, str)
    def change(self, key, action):
        if self.store and action in {"complete", "reopen", "dismiss", "remove"}:
            try:
                self.store.change(key, action)
            except sqlite3.Error:
                self._error = "Could not update this task."
                self.changed.emit()
                return
            self.refresh()
