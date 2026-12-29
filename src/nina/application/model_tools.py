"""Explicit desktop actions for checking and managing model connections."""

import re

from PySide6.QtCore import Property, QObject, Signal, Slot

from .cloud_auto import CloudAutoSession
from .gemini_auto import GeminiAutoSession
from .model_selection import (
    colibri_base,
    desktop_chat_reply,
    desktop_chat_request,
    ollama_origin,
)
from .model_transport import JsonTransport


class ModelTools(QObject):
    updated = Signal()

    def __init__(self, settings, parent=None):
        super().__init__(parent)
        self._settings = settings
        self._transport = JsonTransport(self)
        self._transport.done.connect(self._finished)
        self._transport.failed.connect(self._failed)
        self._gemini = GeminiAutoSession(settings, self)
        self._gemini.models_ready.connect(self._gemini_models)
        self._gemini.answered.connect(self._gemini_answered)
        self._gemini.failed.connect(self._failed)
        self._auto = CloudAutoSession(settings, self)
        self._auto.answered.connect(self._gemini_answered)
        self._auto.failed.connect(self._failed)
        self._job = ""
        self._provider = ""
        self._message = ""
        self._error = False
        self._models = []
        settings.changed.connect(self._setting_changed)

    @Property(bool, notify=updated)
    def busy(self):
        return bool(self._job)

    @Property(str, notify=updated)
    def message(self):
        return self._message

    @Property(bool, notify=updated)
    def hasError(self):
        return self._error

    @Property("QStringList", notify=updated)
    def models(self):
        return self._models

    @Slot()
    def listModels(self):
        if self._settings.values["ai.providerId"] == "google_gemini":
            self._begin("gemini_list", "Discovering Gemini models…")
            self._gemini.start()
            return
        try:
            if self._settings.values["ai.providerId"] == "colibri":
                base = colibri_base(self._settings.values["ai.baseUrl"])
                self._begin("colibri", "Checking the local Colibri server…")
                self._transport.request(base + "/models", timeout_ms=15_000)
                return
            origin = self._ollama()
        except ValueError as error:
            self._failed(str(error))
            return
        self._begin("list", "Looking for installed models…")
        self._transport.request(origin + "/api/tags", timeout_ms=10_000)

    @Slot()
    def testConnection(self):
        prompt = [{"role": "user", "content": "Connection check. Reply with OK."}]
        prefs = self._settings.values
        if prefs["ai.providerId"] == "cloud_auto":
            self._begin("cloud_auto", "Selecting an available cloud model…")
            self._auto.start(prompt)
            return
        if prefs["ai.providerId"] == "google_gemini" and not prefs["ai.model"].strip():
            self._begin("gemini_test", "Selecting a Gemini model…")
            self._gemini.start(prompt)
            return
        try:
            route = desktop_chat_request(
                self._settings, prompt
            )
        except ValueError as error:
            self._failed(str(error))
            return
        self._provider = route.provider
        self._begin("test", "Waiting for a model reply…")
        self._transport.request(
            route.url,
            route.headers,
            route.payload,
            timeout_ms=600_000 if route.provider == "colibri" else 120_000,
        )

    @Slot(str)
    def pullModel(self, name):
        name = name.strip()
        try:
            origin = self._ollama()
            if not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9_.:/-]{0,149}", name):
                raise ValueError("Enter a valid Ollama model tag before downloading.")
        except ValueError as error:
            self._failed(str(error))
            return
        self._begin("pull", f"Downloading {name} in Ollama…")
        self._transport.request(
            origin + "/api/pull",
            payload={"model": name, "stream": False},
            timeout_ms=1_800_000,
        )

    @Slot()
    def cancel(self):
        self._auto.cancel()
        self._gemini.cancel()
        self._transport.cancel()
        self._job = ""
        self._message = "Request cancelled."
        self._error = False
        self.updated.emit()

    def _ollama(self):
        if self._settings.values["ai.providerId"] != "ollama":
            raise ValueError("Installed model management is available only for Ollama.")
        return ollama_origin(self._settings.values["ai.baseUrl"])

    def _begin(self, job, label):
        self._job = job
        self._message = label
        self._error = False
        self.updated.emit()

    def _setting_changed(self, key):
        if key in {
            "ai.providerId",
            "ai.baseUrl",
            "ai.model",
            "ai.cloudApproved",
            "ai.keys",
            "ai.lowMemory",
            "ai.autoDisabled",
        }:
            self._transport.cancel()
            self._job = ""
            self._message = ""
            self._error = False
            if key in {"ai.providerId", "ai.baseUrl", "ai.keys", "ai.cloudApproved"}:
                self._models = []
            self.updated.emit()

    def _finished(self, body):
        job, self._job = self._job, ""
        if job == "colibri":
            rows = body.get("data")
            self._models = sorted(
                {
                    row["id"]
                    for row in (rows if isinstance(rows, list) else [])
                    if isinstance(row, dict)
                    and isinstance(row.get("id"), str)
                    and 0 < len(row["id"].strip()) <= 200
                }
            )
            if not self._models:
                self._failed("No model found. Start coli serve and check the server address.")
                return
            self._message = "Select a model from the local Colibri server."
        elif job == "list":
            rows = body.get("models")
            if not isinstance(rows, list):
                self._failed("Ollama returned an invalid model list.")
                return
            self._models = sorted(
                {
                    row["name"]
                    for row in rows
                    if isinstance(row, dict)
                    and isinstance(row.get("name"), str)
                    and row["name"].strip()
                }
            )
            self._message = (
                f"{len(self._models)} installed model(s)."
                if self._models
                else "No models installed. Enter a model tag, then choose Download."
            )
        elif job == "test":
            try:
                desktop_chat_reply(self._provider, body)
            except ValueError as error:
                self._failed(str(error))
                return
            model = body.get("model")
            if self._provider == "freellmapi" and isinstance(model, str) and re.fullmatch(
                r"[A-Za-z0-9][A-Za-z0-9_.:/@+ -]{0,199}", model
            ):
                self._message = f"Connection verified with {model}."
            else:
                self._message = "Connection verified. The selected model returned a text reply."
        elif job == "pull":
            if body.get("status") != "success":
                self._failed("Ollama did not confirm the download. Check model tag and disk space.")
                return
            self._message = "Model downloaded. Refresh installed models to see it."
        self.updated.emit()

    def _gemini_models(self, models):
        self._models = models
        self._job = ""
        self._message = f"{len(models)} Gemini chat models. Choose Auto or pin a model."
        self.updated.emit()

    def _gemini_answered(self, _answer, model):
        self._job = ""
        self._message = f"Connection verified with {model}."
        self.updated.emit()

    def _failed(self, message):
        self._job = ""
        self._message = message
        self._error = True
        self.updated.emit()
