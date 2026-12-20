"""Opt-in asynchronous local semantic retrieval, without new dependencies."""

import re
import sqlite3

from PySide6.QtCore import QObject, Signal

from nina.application.model_selection import ollama_origin
from nina.application.model_transport import JsonTransport
from nina.sps.layers.knowledge.modules.project_knowledge.semantic import (
    BATCH_SIZE,
    MAX_CHUNKS,
    chunk_key,
    rank,
    vectors,
)


class SemanticSearch(QObject):
    done = Signal(object, str)
    failed = Signal(str)
    progress = Signal(str)

    def __init__(self, parent=None):
        super().__init__(parent)
        self.transport = JsonTransport(self)
        self.transport.done.connect(self.receive)
        self.transport.failed.connect(self.fail)
        self.cache = {}
        self.route = None
        self.cancel()

    def cancel(self, *, invalidate=False):
        self.transport.cancel()
        self.active = False
        self.rows = []
        self.pending = []
        self.batch = []
        self.query_vector = None
        self.query = ""
        self.checking_model = False
        self.truncated = False
        if invalidate:
            self.cache.clear()
            self.route = None

    def start(self, index, query, endpoint, model):
        self.cancel()
        try:
            if (
                not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9_.-]*(?::[A-Za-z0-9_.-]+)?", model)
                or len(model) > 120
                or model.lower().endswith(("-cloud", ":cloud"))
            ):
                raise ValueError("Enter an installed, non-cloud Ollama embedding model tag.")
            route = (ollama_origin(endpoint), model)
            self.requested_route = route
            if index is None:
                raise ValueError("Local knowledge index unavailable.")
            rows = index.db.execute(
                "SELECT path,line,body FROM chunks ORDER BY rowid LIMIT ?", (MAX_CHUNKS + 1,)
            ).fetchall()
        except (ValueError, sqlite3.Error) as error:
            self.fail(str(error))
            return
        self.truncated = len(rows) > MAX_CHUNKS
        self.rows = rows[:MAX_CHUNKS]
        if not self.rows:
            self.done.emit([], "")
            return
        self.active = self.checking_model = True
        self.query = query
        self.progress.emit("Checking installed local embedding model…")
        self.transport.request(route[0] + "/api/tags", timeout_ms=15000)

    def check_model(self, body):
        endpoint, model = self.requested_route
        tag = model if ":" in model else model + ":latest"
        models = body.get("models")
        if not isinstance(models, list):
            raise ValueError("Cannot verify the installed embedding model.")
        for entry in models:
            if not isinstance(entry, dict):
                continue
            if entry.get("name") not in (model, tag) and entry.get("model") not in (model, tag):
                continue
            digest = entry.get("digest")
            size = entry.get("size")
            if (
                isinstance(digest, str)
                and digest
                and type(size) is int
                and size > 0
                and not entry.get("remote_model")
                and not entry.get("remote_host")
            ):
                route = (endpoint, tag, digest)
                if route != self.route:
                    self.cache.clear()
                    self.route = route
                keys = {chunk_key(row) for row in self.rows}
                self.cache = {key: value for key, value in self.cache.items() if key in keys}
                self.checking_model = False
                self.progress.emit("Embedding question locally…")
                self.request([self.query], keep_alive="30s" if keys - self.cache.keys() else 0)
                return
        raise ValueError(
            "Embedding model not verified as installed locally. Install a local embedding model first."
        )

    def request(self, inputs, keep_alive):
        endpoint, model, _digest = self.route
        self.transport.request(
            endpoint + "/api/embed",
            {},
            {"model": model, "input": inputs, "keep_alive": keep_alive, "truncate": False},
            timeout_ms=120_000,
        )

    def receive(self, body):
        if not self.active:
            return
        try:
            if self.checking_model:
                self.check_model(body)
                return
            if self.query_vector is None:
                self.query_vector = vectors(body, 1)[0]
                self.cache = {
                    key: value
                    for key, value in self.cache.items()
                    if len(value) == len(self.query_vector)
                }
                # Avoid duplicate embeddings for identical chunks.
                missing = {
                    chunk_key(row): row for row in self.rows if chunk_key(row) not in self.cache
                }
                self.pending = list(missing.values())
            else:
                result = vectors(body, len(self.batch), len(self.query_vector))
                self.cache.update(
                    (chunk_key(row), vector) for row, vector in zip(self.batch, result)
                )
            if self.pending:
                self.batch, self.pending = self.pending[:BATCH_SIZE], self.pending[BATCH_SIZE:]
                self.progress.emit(f"Embedding local passages · {len(self.cache)} cached…")
                self.request([row[2] for row in self.batch], "30s" if self.pending else 0)
                return
            hits = rank(self.query_vector, self.rows, self.cache)
            warning = (
                f"Semantic search limited to the first {MAX_CHUNKS} passages; keyword search covers all sources.\n"
                if self.truncated
                else ""
            )
            self.cancel()
            self.done.emit(hits, warning)
        except (ValueError, OverflowError) as error:
            self.fail(str(error))

    def fail(self, message):
        self.cancel(invalidate=True)
        self.failed.emit(message)
