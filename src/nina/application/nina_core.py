"""Desktop access to typed memory, approved personality revisions and routing evidence."""

import sqlite3

from PySide6.QtCore import Property, QObject, QTimer, Signal, Slot

from nina.sps.layers.knowledge.modules.context_retrieval.personal_memory.store import (
    KINDS,
    MemoryStore,
    draft_fact,
    utc_now,
)
from nina.sps.layers.software_dna.modules.capability_registry import TaskCapabilityRegistry

STYLES = {
    "Balanced": "Use clear, practical language.",
    "Concise": "Answer briefly and directly.",
    "Teaching": "Explain the reasoning step by step with a small example.",
}


class NinaCore(QObject):
    changed = Signal()

    def __init__(self, folder="", parent=None):
        super().__init__(parent)
        self.store = MemoryStore(folder)
        self.db = self.store.db
        with self.db:
            self.db.executescript("""
                CREATE TABLE IF NOT EXISTS personality(
                    version INTEGER PRIMARY KEY, style TEXT, updated INTEGER);
                CREATE TABLE IF NOT EXISTS skill_usage(
                    revision TEXT PRIMARY KEY, successes INTEGER, failures INTEGER,
                    updated INTEGER);
                CREATE TABLE IF NOT EXISTS attempts(
                    id INTEGER PRIMARY KEY, provider TEXT, model TEXT, task TEXT,
                    elapsed INTEGER, outcome TEXT, created INTEGER, rating INTEGER DEFAULT 0);
            """)
            self.db.execute(
                "INSERT OR IGNORE INTO personality VALUES (1,'Balanced',?)", (utc_now(),)
            )
        self._registry = TaskCapabilityRegistry()
        self._timer = QTimer(self)
        self._timer.timeout.connect(self.refresh)
        self._timer.start(60000)
        self.refresh()

    @Slot()
    def refresh(self):
        self._facts = self.store.records()
        self._revisions = [
            dict(row) for row in self.db.execute("SELECT * FROM personality ORDER BY version DESC")
        ]
        self._events = [
            dict(row)
            for row in self.db.execute("SELECT * FROM attempts ORDER BY id DESC LIMIT 100")
        ]
        self.changed.emit()

    @Property("QVariantList", constant=True)
    def kinds(self):
        return [dict(value=k, label=v) for k, v in KINDS.items()]

    @Property("QVariantList", constant=True)
    def styles(self):
        return [dict(value=k, label=k) for k in STYLES]

    def attach_planner(self, planner):
        self._registry = planner.dispatcher.registry
        planner.dispatcher.outcome_listener = self._skill_result
        planner.changed.connect(self.changed)

    def _skill_result(self, capability, succeeded):
        # Background polling must not inflate the user action counts.
        if capability.capability_id in {"task.list", "task.reminder"}:
            return
        try:
            with self.db:
                self.db.execute(
                    """INSERT INTO skill_usage VALUES(?,?,?,?)
                    ON CONFLICT(revision) DO UPDATE SET
                    successes=successes+excluded.successes,
                    failures=failures+excluded.failures, updated=excluded.updated""",
                    (capability.revision_id, int(succeeded), int(not succeeded), utc_now()),
                )
        except sqlite3.Error:
            # A telemetry failure must never cause a completed task to be repeated.
            return
        self.changed.emit()

    @Property("QVariantList", notify=changed)
    def skills(self):
        counts = {
            row["revision"]: dict(row) for row in self.db.execute("SELECT * FROM skill_usage")
        }
        rows = self._registry.export()
        for row in rows:
            row.update(
                counts.get(row["revision_id"], {"successes": 0, "failures": 0, "updated": 0})
            )
        return rows

    @staticmethod
    def _review_attempts(events):
        recent = events[:3]
        if len(recent) < 2 or recent[0]["outcome"] == "reply":
            return ""
        failures = [event["outcome"] for event in recent if event["outcome"] != "reply"]
        if len(failures) < 2:
            return ""
        if failures[0] in {"401", "403"}:
            return "Access failed. Check the provider key and model permissions."
        if failures[0] == "429":
            return "Rate limited. Review quota and enable a fallback provider."
        return "Repeated failures. Check model availability and the fallback order."

    @Property("QVariantList", notify=changed)
    def performance(self):
        groups = {}
        for attempt in self._events:
            key = attempt["provider"], attempt["model"], attempt["task"]
            groups.setdefault(key, []).append(attempt)
        summary = []
        for (provider, model, task), events in groups.items():
            replies = [e for e in events if e["outcome"] == "reply"]
            summary.append(
                dict(
                    provider=provider,
                    model=model,
                    task=task,
                    count=len(events),
                    replies=len(replies),
                    latency=round(sum(e["elapsed"] for e in replies) / len(replies))
                    if replies
                    else 0,
                    feedback=sum(e["rating"] for e in events),
                    advice=self._review_attempts(events),
                )
            )
        return summary

    @Property("QVariantList", notify=changed)
    def facts(self):
        return self._facts

    @Property("QVariantList", notify=changed)
    def revisions(self):
        return self._revisions

    @Property("QVariantList", notify=changed)
    def events(self):
        return self._events

    @Property(str, notify=changed)
    def style(self):
        return self._revisions[0]["style"]

    @Slot(str, result=bool)
    def approveStyle(self, style):
        if style not in STYLES or style == self.style:
            return False
        with self.db:
            self.db.execute(
                "INSERT INTO personality(style,updated) VALUES (?,?)", (style, utc_now())
            )
        self.refresh()
        return True

    @Slot(str, result="QVariantMap")
    def draft(self, text):
        return draft_fact(text)

    @Slot("QVariantMap", result=str)
    def save(self, item):
        try:
            self.store.save(item)
            self.refresh()
        except sqlite3.IntegrityError:
            return "This memory already exists."
        except (ValueError, TypeError, KeyError, OverflowError):
            return "Check all fields, confidence and expiry."
        except sqlite3.Error:
            return "Local storage is unavailable."
        return ""

    @Slot(str, int)
    def forget(self, kind, key):
        self.store.forget(kind, key)
        self.refresh()

    @Slot(str, result="QStringList")
    def find(self, question):
        lines = self.store.recall(question)
        self.refresh()
        return lines

    def record(self, route, task, elapsed, outcome):
        with self.db:
            self.db.execute(
                "INSERT INTO attempts(provider,model,task,elapsed,outcome,created) "
                "VALUES(?,?,?,?,?,?)",
                (*route, task, elapsed, outcome, utc_now()),
            )
            self.db.execute("DELETE FROM attempts WHERE id <= (SELECT MAX(id)-500 FROM attempts)")
        self.refresh()

    @Slot(int, int)
    def rate(self, key, rating):
        if rating in (-1, 0, 1):
            with self.db:
                self.db.execute(
                    "UPDATE attempts SET rating=? WHERE id=? AND outcome='reply'", (rating, key)
                )
            self.refresh()

    def rank(self, routes, task):
        def score(route):
            recent = [
                e for e in self.events if (e["provider"], e["model"]) == route and e["task"] == task
            ][:10]
            if not recent:
                return 0
            return sum(
                (1 if e["outcome"] == "reply" else -2)
                + 2 * e["rating"]
                - min(e["elapsed"] / 30000, 1)
                for e in recent
            ) / (len(recent) + 2)

        return sorted(routes, key=score, reverse=True)

    def answer(self, question, settings):
        text = question.strip().casefold().rstrip("?.!")
        if text in {
            "which brain are you using",
            "which model are you using",
            "tumhara brain konsa hai",
        }:
            provider = settings.currentProvider.get("display_name", "Demo preview")
            model = settings.values["ai.model"]
            return f"Selected route: {provider}" + (f" / {model}" if model else "")
        if text in {"what can you do", "what are your skills", "tum kya kar sakti ho"}:
            return (
                "My registered task skills include "
                + ", ".join(s["intent"].lower() for s in self.skills)
                + "."
            )
        if text in {"what is your personality", "what is your response style"}:
            return f"{self.style}. {STYLES[self.style]}"
        return None
