"""History: every saved conversation grouped by day, with search and bulk delete.

Reads and deletes go through ``ConversationsController`` so the open
conversation and the Conversations screen stay consistent.
"""
from __future__ import annotations

from PySide6.QtCore import (
    QAbstractListModel,
    QModelIndex,
    QObject,
    Property,
    Qt,
    Signal,
    Slot,
)

from .conversations import ConversationsController
from .timefmt import format_clock, format_day


class HistoryModel(QAbstractListModel):
    IdRole, TitleRole, PreviewRole, TimeRole, SectionRole, CountRole, SelectedRole = (
        Qt.UserRole + i for i in range(1, 8)
    )

    def __init__(self, parent=None):
        super().__init__(parent)
        self._rows: list[dict] = []
        self._selected: set[int] = set()

    def roleNames(self):
        return {
            self.IdRole: b"convId",
            self.TitleRole: b"title",
            self.PreviewRole: b"preview",
            self.TimeRole: b"time",
            self.SectionRole: b"section",
            self.CountRole: b"messageCount",
            self.SelectedRole: b"selected",
        }

    def rowCount(self, parent=QModelIndex()):
        return 0 if parent.isValid() else len(self._rows)

    def data(self, index, role=Qt.DisplayRole):
        if not index.isValid() or not (0 <= index.row() < len(self._rows)):
            return None
        r = self._rows[index.row()]
        if role == self.IdRole:
            return r["id"]
        if role == self.TitleRole:
            return r["title"] or "New conversation"
        if role == self.PreviewRole:
            return " ".join(r["preview"].split())
        if role == self.TimeRole:
            return format_clock(r["updated_at"])
        if role == self.SectionRole:
            day = format_day(r["updated_at"])
            return day if day in ("Today", "Yesterday") else "Earlier"
        if role == self.CountRole:
            return r["message_count"]
        if role == self.SelectedRole:
            return r["id"] in self._selected
        return None

    # ---- data -----------------------------------------------------------
    def set_rows(self, rows: list[dict]) -> None:
        self.beginResetModel()
        self._rows = rows
        self._selected &= {r["id"] for r in rows}  # drop selections that no longer exist
        self.endResetModel()

    def ids(self) -> list[int]:
        return [r["id"] for r in self._rows]

    @property
    def selected(self) -> set[int]:
        return self._selected

    def toggle(self, conv_id: int) -> None:
        for row, r in enumerate(self._rows):
            if r["id"] == conv_id:
                self._selected ^= {conv_id}
                i = self.index(row, 0)
                self.dataChanged.emit(i, i, [self.SelectedRole])
                return

    def set_selection(self, ids: set[int]) -> None:
        if ids == self._selected:
            return
        self._selected = set(ids)
        if self._rows:
            self.dataChanged.emit(self.index(0, 0), self.index(len(self._rows) - 1, 0), [self.SelectedRole])


class HistoryController(QObject):
    queryChanged = Signal()
    selectionChanged = Signal()
    selectModeChanged = Signal()
    entriesChanged = Signal()

    def __init__(self, conversations: ConversationsController, parent=None):
        super().__init__(parent)
        self._conv = conversations
        self._query = ""
        self._select_mode = False
        self._model = HistoryModel(self)
        self._total = 0
        self._conv.listChanged.connect(self.refresh)
        self.refresh()

    # ---- properties -----------------------------------------------------
    @Property(QObject, constant=True)
    def entries(self):
        return self._model

    @Property(str, notify=queryChanged)
    def query(self) -> str:
        return self._query

    @query.setter
    def query(self, value: str) -> None:
        if value != self._query:
            self._query = value
            self.queryChanged.emit()
            self.refresh()

    @Property(bool, notify=selectModeChanged)
    def selectMode(self) -> bool:
        return self._select_mode

    @Property(int, notify=selectionChanged)
    def selectedCount(self) -> int:
        return len(self._model.selected)

    @Property(int, notify=entriesChanged)
    def visibleCount(self) -> int:
        return self._model.rowCount()

    @Property(int, notify=entriesChanged)
    def totalCount(self) -> int:
        """All stored conversations, ignoring the search filter."""
        return self._total

    @Property(bool, notify=selectionChanged)
    def allSelected(self) -> bool:
        n = self._model.rowCount()
        return n > 0 and len(self._model.selected) == n

    # ---- slots ----------------------------------------------------------
    @Slot()
    def refresh(self) -> None:
        self._model.set_rows(self._conv.search(self._query))
        self._total = self._conv.totalCount
        self.entriesChanged.emit()
        self.selectionChanged.emit()

    @Slot(bool)
    def setSelectMode(self, on: bool) -> None:
        if on != self._select_mode:
            self._select_mode = on
            if not on:
                self._model.set_selection(set())
                self.selectionChanged.emit()
            self.selectModeChanged.emit()

    @Slot(int)
    def toggleSelected(self, conv_id: int) -> None:
        self._model.toggle(conv_id)
        self.selectionChanged.emit()

    @Slot()
    def selectAll(self) -> None:
        """Select every conversation matching the current search, or clear if all are already selected."""
        if self.allSelected:
            self._model.set_selection(set())
        else:
            self._model.set_selection(set(self._model.ids()))
        self.selectionChanged.emit()

    @Slot()
    def deleteSelected(self) -> None:
        ids = sorted(self._model.selected)
        if ids:
            self._conv.removeMany(ids)  # triggers refresh through listChanged
        self.setSelectMode(False)

    @Slot()
    def deleteAll(self) -> None:
        self._conv.clearAll()
        self.setSelectMode(False)
