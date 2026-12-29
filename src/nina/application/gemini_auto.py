"""Run a bounded Gemini discovery and retry session on the desktop transport."""

from time import monotonic
from urllib.parse import urlencode

from PySide6.QtCore import QObject, Signal

from nina.integrations.ai.providers.cloud import (
    CLOUD_PROVIDER_BASE_URLS,
    cloud_reply,
    cloud_request,
)
from nina.model_gateway.routing_engine.gemini import gemini_chat_models

from .model_selection import cloud_credentials
from .model_transport import JsonTransport


class GeminiAutoSession(QObject):
    models_ready = Signal(object)
    answered = Signal(str, str)
    failed = Signal(str)

    def __init__(self, settings, parent=None):
        super().__init__(parent)
        self._settings = settings
        self._transport = JsonTransport(self)
        self._transport.done.connect(self._response)
        self._transport.failed.connect(self._failure)
        self._health = {}
        self._preferred = ""
        self._catalog = []
        self._catalog_until = 0
        self._clear()
        settings.changed.connect(self._settings_changed)

    def _clear(self):
        self._active = False
        self._key = ""
        self._messages = None
        self._rows = []
        self._pages = 0
        self._candidates = []
        self._model = ""

    def cancel(self):
        self._transport.cancel()
        self._clear()

    def _settings_changed(self, key):
        if key in {"ai.providerId", "ai.baseUrl", "ai.keys"}:
            self._health.clear()
            self._preferred = ""
            self._catalog_until = 0
            self._catalog = []
        if self._active and key in {
            "ai.providerId",
            "ai.baseUrl",
            "ai.keys",
            "ai.model",
            "ai.cloudApproved",
        }:
            self.cancel()
            self.failed.emit("Gemini settings changed. Try again.")

    def start(self, messages=None):
        self.cancel()
        try:
            if self._settings.values["ai.providerId"] != "google_gemini":
                raise ValueError("Select Google Gemini first.")
            self._key = cloud_credentials(self._settings)
        except ValueError as error:
            self.failed.emit(str(error))
            return
        self._active = True
        self._messages = messages
        if messages is not None and monotonic() < self._catalog_until:
            self._route(self._catalog)
        else:
            self._discover()

    def _discover(self, token=""):
        self._pages += 1
        query = {"pageSize": 100}
        if token:
            query["pageToken"] = token
        url = CLOUD_PROVIDER_BASE_URLS["google_gemini"] + "/models?" + urlencode(query)
        self._transport.request(url, {"x-goog-api-key": self._key}, timeout_ms=10_000)

    def _response(self, body):
        if self._model:
            try:
                answer = cloud_reply("google_gemini", body)
            except ValueError as error:
                self.cancel()
                self.failed.emit(str(error))
                return
            model = self._model
            self._preferred = model
            self.cancel()
            self.answered.emit(answer, model)
            return
        rows = body.get("models", [])
        if isinstance(rows, list):
            self._rows.extend(rows)
        token = body.get("nextPageToken")
        if isinstance(token, str) and 0 < len(token) <= 2048 and self._pages < 3:
            self._discover(token)
            return
        models = gemini_chat_models(self._rows)
        if models:
            self._catalog = models
            self._catalog_until = monotonic() + 300
        self._route(models)

    def _route(self, models):
        if not models:
            self.cancel()
            self.failed.emit("Gemini returned no compatible chat models for this key.")
        elif self._messages is None:
            self.cancel()
            self.models_ready.emit(models)
        else:
            now = monotonic()
            self._health = {name: expiry for name, expiry in self._health.items() if expiry > now}
            candidates = [name for name in models if name not in self._health]
            if self._preferred in candidates:
                candidates.remove(self._preferred)
                candidates.insert(0, self._preferred)
            self._candidates = candidates[:3]
            if not self._candidates:
                self.cancel()
                self.failed.emit("Gemini models are cooling down. Try again shortly.")
                return
            self._attempt()

    def _attempt(self):
        self._model = self._candidates.pop(0)
        try:
            url, headers, payload = cloud_request(
                "google_gemini",
                self._settings.values["ai.baseUrl"],
                self._model,
                self._key,
                self._messages,
            )
        except ValueError as error:
            self.cancel()
            self.failed.emit(str(error))
            return
        self._transport.request(url, headers, payload, timeout_ms=45_000)

    def _failure(self, message):
        status = self._transport.last_http_status
        retryable = self._transport.last_timed_out or status == 404 or (
            status is not None and 500 <= status < 600
        )
        if self._model and retryable:
            self._health[self._model] = monotonic() + 60
            if self._candidates:
                self._attempt()
                return
        self.cancel()
        self.failed.emit(message)
