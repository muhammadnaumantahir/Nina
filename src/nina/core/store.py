"""SQLite persistence for conversations and their transcripts.

Pure Python (stdlib only, no Qt) so it is trivial to test and reuse. The
schema is versioned with ``PRAGMA user_version`` so later steps can migrate it.
"""

from __future__ import annotations

import sqlite3
import time
from pathlib import Path

SCHEMA_VERSION = 1
TITLE_MAX = 48
ROLES = ("user", "assistant")

_SCHEMA_V1 = """
CREATE TABLE conversations (
    id         INTEGER PRIMARY KEY AUTOINCREMENT,
    title      TEXT    NOT NULL DEFAULT '',
    created_at REAL    NOT NULL,
    updated_at REAL    NOT NULL
);
CREATE TABLE messages (
    id              INTEGER PRIMARY KEY AUTOINCREMENT,
    conversation_id INTEGER NOT NULL REFERENCES conversations(id) ON DELETE CASCADE,
    role            TEXT    NOT NULL CHECK (role IN ('user', 'assistant')),
    text            TEXT    NOT NULL,
    created_at      REAL    NOT NULL
);
CREATE INDEX idx_messages_conversation ON messages(conversation_id, id);
CREATE INDEX idx_conversations_updated ON conversations(updated_at DESC);
"""


def make_title(text: str) -> str:
    """Short single-line title derived from the first user message."""
    one_line = " ".join(text.split())
    if len(one_line) <= TITLE_MAX:
        return one_line
    return one_line[: TITLE_MAX - 1].rstrip() + "…"


def _like(query: str) -> str:
    escaped = query.replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_")
    return f"%{escaped}%"


class ConversationStore:
    def __init__(self, path: str | Path = ":memory:"):
        self._path = str(path)
        if self._path != ":memory:":
            Path(self._path).parent.mkdir(parents=True, exist_ok=True)
        self._db = sqlite3.connect(self._path)
        self._db.row_factory = sqlite3.Row
        self._db.execute("PRAGMA foreign_keys = ON")
        self._migrate()

    def _migrate(self) -> None:
        version = self._db.execute("PRAGMA user_version").fetchone()[0]
        if version == 0:
            with self._db:
                self._db.executescript(_SCHEMA_V1)
                self._db.execute(f"PRAGMA user_version = {SCHEMA_VERSION}")
        elif version > SCHEMA_VERSION:
            raise RuntimeError(
                f"Conversation database is version {version}; this Nina only understands up to {SCHEMA_VERSION}."
            )

    def close(self) -> None:
        self._db.close()

    # ---- conversations --------------------------------------------------
    def create_conversation(self, title: str = "", now: float | None = None) -> int:
        now = time.time() if now is None else now
        with self._db:
            cur = self._db.execute(
                "INSERT INTO conversations (title, created_at, updated_at) VALUES (?, ?, ?)",
                (title.strip(), now, now),
            )
        return int(cur.lastrowid)

    def get_conversation(self, conv_id: int) -> dict | None:
        row = self._db.execute(
            "SELECT id, title, created_at, updated_at FROM conversations WHERE id = ?", (conv_id,)
        ).fetchone()
        return dict(row) if row else None

    def rename(self, conv_id: int, title: str) -> bool:
        title = " ".join(title.split())
        if not title:
            return False
        with self._db:
            cur = self._db.execute(
                "UPDATE conversations SET title = ? WHERE id = ?", (title, conv_id)
            )
        return cur.rowcount > 0

    def delete(self, conv_id: int) -> bool:
        with self._db:
            cur = self._db.execute("DELETE FROM conversations WHERE id = ?", (conv_id,))
        return cur.rowcount > 0

    def purge_older_than(self, days: int, keep: int | None = None, now: float | None = None) -> int:
        """Delete conversations last active more than ``days`` days ago (never ``keep``). Returns the count."""
        if days <= 0:
            return 0
        cutoff = (time.time() if now is None else now) - days * 86400
        with self._db:
            cur = self._db.execute(
                "DELETE FROM conversations WHERE updated_at < ? AND id IS NOT ?", (cutoff, keep)
            )
        return cur.rowcount

    def clear(self) -> None:
        with self._db:
            self._db.execute("DELETE FROM conversations")

    def list_conversations(self, query: str = "") -> list[dict]:
        """Newest first. ``query`` matches the title or any message (case-insensitive)."""
        sql = (
            "SELECT c.id, c.title, c.created_at, c.updated_at,"
            " (SELECT COUNT(*) FROM messages m WHERE m.conversation_id = c.id) AS message_count,"
            " COALESCE((SELECT m.text FROM messages m WHERE m.conversation_id = c.id"
            "           ORDER BY m.id DESC LIMIT 1), '') AS preview"
            " FROM conversations c"
        )
        args: list = []
        query = query.strip()
        if query:
            sql += (
                " WHERE c.title LIKE ? ESCAPE '\\' OR EXISTS ("
                "SELECT 1 FROM messages m WHERE m.conversation_id = c.id AND m.text LIKE ? ESCAPE '\\')"
            )
            args += [_like(query), _like(query)]
        sql += " ORDER BY c.updated_at DESC, c.id DESC"
        return [dict(r) for r in self._db.execute(sql, args)]

    # ---- messages -------------------------------------------------------
    def add_message(self, conv_id: int, role: str, text: str, now: float | None = None) -> int:
        if role not in ROLES:
            raise ValueError(f"Unknown role: {role!r}")
        now = time.time() if now is None else now
        with self._db:
            cur = self._db.execute(
                "INSERT INTO messages (conversation_id, role, text, created_at) VALUES (?, ?, ?, ?)",
                (conv_id, role, text, now),
            )
            self._db.execute("UPDATE conversations SET updated_at = ? WHERE id = ?", (now, conv_id))
            if role == "user":  # first user message names the conversation
                self._db.execute(
                    "UPDATE conversations SET title = ? WHERE id = ? AND title = ''",
                    (make_title(text), conv_id),
                )
        return int(cur.lastrowid)

    def past_user_messages(self, exclude: int) -> list[str]:
        """Bounded recent user statements from other saved conversations."""
        return [
            row[0]
            for row in self._db.execute(
                """SELECT substr(text,1,1200) FROM messages
               WHERE role='user' AND conversation_id!=? ORDER BY id DESC LIMIT 400""",
                (exclude,),
            )
        ]

    def messages(self, conv_id: int) -> list[dict]:
        rows = self._db.execute(
            "SELECT id, role, text, created_at FROM messages WHERE conversation_id = ? ORDER BY id",
            (conv_id,),
        )
        return [dict(r) for r in rows]
