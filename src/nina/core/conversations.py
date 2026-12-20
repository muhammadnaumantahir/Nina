"""Qt bindings for the conversation store.

``ConversationsController`` is exposed to QML as ``Conversations``. It owns the
*current* conversation: everything Nina hears and says is appended to it, and
the Conversations screen lets the user open, rename, search and delete them.
"""

from __future__ import annotations

from PySide6.QtCore import (
    Property,
    QAbstractListModel,
    QModelIndex,
    QObject,
    Qt,
    Signal,
    Slot,
)

from .store import ConversationStore
from .timefmt import format_clock, format_when


class ConversationListModel(QAbstractListModel):
    IdRole, TitleRole, PreviewRole, WhenRole, CountRole = (Qt.UserRole + i for i in range(1, 6))

    def __init__(self, parent=None):
        super().__init__(parent)
        self._rows: list[dict] = []

    def roleNames(self):
        return {
            self.IdRole: b"convId",
            self.TitleRole: b"title",
            self.PreviewRole: b"preview",
            self.WhenRole: b"when",
            self.CountRole: b"messageCount",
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
        if role == self.WhenRole:
            return format_when(r["updated_at"])
        if role == self.CountRole:
            return r["message_count"]
        return None

    def set_rows(self, rows: list[dict]) -> None:
        self.beginResetModel()
        self._rows = rows
        self.endResetModel()


class MessageListModel(QAbstractListModel):
    IdRole, RoleRole, TextRole, TimeRole = (Qt.UserRole + i for i in range(1, 5))

    def __init__(self, parent=None):
        super().__init__(parent)
        self._rows: list[dict] = []

    def roleNames(self):
        return {
            self.IdRole: b"messageId",
            self.RoleRole: b"sender",
            self.TextRole: b"text",
            self.TimeRole: b"time",
        }

    def rowCount(self, parent=QModelIndex()):
        return 0 if parent.isValid() else len(self._rows)

    def data(self, index, role=Qt.DisplayRole):
        if not index.isValid() or not (0 <= index.row() < len(self._rows)):
            return None
        r = self._rows[index.row()]
        if role == self.IdRole:
            return r["id"]
        if role == self.RoleRole:
            return r["role"]
        if role == self.TextRole:
            return r["text"]
        if role == self.TimeRole:
            return format_clock(r["created_at"])
        return None

    def set_rows(self, rows: list[dict]) -> None:
        self.beginResetModel()
        self._rows = rows
        self.endResetModel()


class ConversationsController(QObject):
    currentChanged = Signal()
    queryChanged = Signal()
    listChanged = Signal()

    def __init__(self, store: ConversationStore, parent=None):
        super().__init__(parent)
        self._store = store
        self._current = -1
        self._query = ""
        self._list = ConversationListModel(self)
        self._messages = MessageListModel(self)
        self._total = 0
        self._refresh_list()

    # ---- properties -----------------------------------------------------
    @Property(QObject, constant=True)
    def conversations(self):
        return self._list

    @Property(QObject, constant=True)
    def messages(self):
        return self._messages

    @Property(int, notify=currentChanged)
    def currentId(self) -> int:
        """Id of the open conversation, or -1 when the next message will start a new one."""
        return self._current

    @Property(str, notify=currentChanged)
    def currentTitle(self) -> str:
        conv = self._store.get_conversation(self._current) if self._current >= 0 else None
        return (conv["title"] if conv else "") or "New conversation"

    @Property(int, notify=currentChanged)
    def messageCount(self) -> int:
        return self._messages.rowCount()

    @Property(str, notify=queryChanged)
    def query(self) -> str:
        return self._query

    @query.setter
    def query(self, value: str) -> None:
        if value != self._query:
            self._query = value
            self.queryChanged.emit()
            self._refresh_list()

    @Property(int, notify=listChanged)
    def totalCount(self) -> int:
        """Number of stored conversations, ignoring the search filter."""
        return self._total

    @Property(int, notify=listChanged)
    def visibleCount(self) -> int:
        return self._list.rowCount()

    def search(self, query: str = "") -> list[dict]:
        """Stored conversations (newest first) whose title or messages match ``query``."""
        return self._store.list_conversations(query)

    # ---- recording (called by the assistant) ---------------------------
    def record(self, role: str, text: str) -> None:
        text = text.strip()
        if not text:
            return
        if self._current < 0 or self._store.get_conversation(self._current) is None:
            self._current = self._store.create_conversation()
        self._store.add_message(self._current, role, text)
        self._reload_current()
        self._refresh_list()

    def memory_context(self, question):
        import sqlite3

        from nina.sps.layers.knowledge.modules.context_retrieval.personal_memory.recall import (
            recall,
        )

        try:
            snippets = [
                " ".join(text.split())[:300]
                for text in self._store.past_user_messages(self._current)
            ]
            return recall("\n".join(snippets), question)
        except sqlite3.Error:
            return []

    def model_context(self) -> list[dict]:
        """Return a bounded window from this conversation before recording a new turn."""
        if self._current < 0:
            return []
        recent = self._store.messages(self._current)[-12:]
        chosen = []
        budget = 12000
        for row in reversed(recent):
            content = row["text"]
            if len(content) > budget:
                break
            chosen.append({"role": row["role"], "content": content})
            budget -= len(content)
        return list(reversed(chosen))

    def record_reply(self, conversation_id: int, text: str) -> None:
        """Do not append an in-flight reply to a different or deleted conversation."""
        if conversation_id < 0 or self._store.get_conversation(conversation_id) is None:
            return
        self._store.add_message(conversation_id, "assistant", text)
        if conversation_id == self._current:
            self._reload_current()
        self._refresh_list()

    # ---- slots ----------------------------------------------------------
    @Slot()
    def newConversation(self) -> None:
        """Detach from the open conversation; the next message starts a fresh one."""
        self._current = -1
        self._reload_current()

    @Slot(int)
    def open(self, conv_id: int) -> None:
        if self._store.get_conversation(conv_id) is None:
            return
        self._current = conv_id
        self._reload_current()

    @Slot(int, str)
    def rename(self, conv_id: int, title: str) -> None:
        if self._store.rename(conv_id, title):
            self._refresh_list()
            if conv_id == self._current:
                self.currentChanged.emit()

    @Slot(int)
    def remove(self, conv_id: int) -> None:
        if self._store.delete(conv_id):
            if conv_id == self._current:
                self._current = -1
                self._reload_current()
            self._refresh_list()

    @Slot("QVariantList")
    def removeMany(self, ids) -> None:
        """Delete several conversations at once (used by History bulk delete)."""
        removed = [i for i in (int(x) for x in ids) if self._store.delete(i)]
        if not removed:
            return
        if self._current in removed:
            self._current = -1
            self._reload_current()
        self._refresh_list()

    def applyRetention(self, days: int) -> int:
        """Drop conversations older than ``days`` (0 = keep everything); the open one is kept."""
        removed = self._store.purge_older_than(
            days, keep=self._current if self._current >= 0 else None
        )
        if removed:
            self._refresh_list()
        return removed

    @Slot()
    def clearAll(self) -> None:
        self._store.clear()
        self._current = -1
        self._reload_current()
        self._refresh_list()

    # ---- internals ------------------------------------------------------
    def _reload_current(self) -> None:
        rows = self._store.messages(self._current) if self._current >= 0 else []
        self._messages.set_rows(rows)
        self.currentChanged.emit()

    def _refresh_list(self) -> None:
        self._list.set_rows(self._store.list_conversations(self._query))
        self._total = (
            len(self._store.list_conversations()) if self._query.strip() else self._list.rowCount()
        )
        self.listChanged.emit()
