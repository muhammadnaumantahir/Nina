"""Direct cloud selection and failover for a single desktop request."""

import re
import sqlite3
from time import monotonic

from PySide6.QtCore import QObject, Signal

from nina.integrations.ai.providers.cloud import (
    CLOUD_PROVIDER_BASE_URLS,
    cloud_reply,
    cloud_request,
)
from nina.model_gateway.routing_engine.cloud_auto import AUTO_MODELS
from nina.model_gateway.routing_engine.gemini import gemini_chat_models
from nina.platform.security.secret_store import SecretStoreUnavailable

from .model_transport import JsonTransport


class CloudAutoSession(QObject):
    answered = Signal(str, str)
    failed = Signal(str)

    def __init__(self, settings, parent=None):
        super().__init__(parent)
        self._settings = settings
        self._transport = JsonTransport(self)
        self._transport.done.connect(self._response)
        self._transport.failed.connect(self._failure)
        self._cooldowns = {}
        self._preferred = None
        self._gemini_models = []
        self._catalog_until = 0
        self.cancel()
        settings.changed.connect(self._settings_changed)

    def cancel(self):
        self._transport.cancel()
        self._keys = {}
        self._messages = None
        self._candidates = []
        self._route = None
        self._attempts = 0

    def _settings_changed(self, key):
        if key == "ai.keys":
            self._cooldowns.clear()
            self._preferred = None
            self._catalog_until = 0
        if self._messages is not None and key in {
            "ai.keys",
            "ai.providerId",
            "ai.cloudApproved",
            "ai.autoDisabled",
        }:
            self.cancel()
            self.failed.emit("Cloud settings changed. Try again.")

    def start(self, messages):
        self.cancel()
        prefs = self._settings.values
        if prefs["ai.providerId"] != "cloud_auto" or not prefs["ai.cloudApproved"]:
            self.failed.emit("Allow cloud requests for Nina Auto in AI Configuration first.")
            return
        disabled = prefs.get("ai.autoDisabled", {})
        hub = getattr(self._settings, "hub", None)
        chosen = hub.routes() if hub else []
        providers = dict.fromkeys(p for p, _ in chosen) if hub and hub.active else AUTO_MODELS
        for provider in providers:
            if provider in disabled:
                continue
            try:
                key = self._settings.api_key_for_provider(provider)
            except SecretStoreUnavailable:
                continue
            if key and all(33 <= ord(char) <= 126 for char in key):
                self._keys[provider] = key
        if not self._keys:
            self.failed.emit("Add and enable a provider in Models & API before using Nina Auto.")
            return
        self._messages = messages
        question = messages[-1]["content"].casefold()
        if re.search(r"\b(code|python|debug|function|sql|javascript|flutter)\b", question):
            self._task = "coding"
        elif re.search(r"[؀-ۿ]|\b(kya|mein|urdu|kaise|kaisy|hai|hain)\b", question):
            self._task = "urdu"
        else:
            self._task = "chat"
        self._chosen = [route for route in chosen if route[0] in self._keys]
        if (
            not self._chosen
            and "google_gemini" in self._keys
            and monotonic() >= self._catalog_until
        ):
            self._transport.request(
                CLOUD_PROVIDER_BASE_URLS["google_gemini"] + "/models?pageSize=100",
                {"x-goog-api-key": self._keys["google_gemini"]},
                timeout_ms=10_000,
            )
        else:
            self._plan()

    def _plan(self):
        now = monotonic()
        configured = [
            (provider, self._gemini_models[:3] if provider == "google_gemini" else models)
            for provider, models in AUTO_MODELS.items()
            if provider in self._keys
        ]
        # Try each provider's first model before its second model.
        routes = [
            (provider, models[index])
            for index in range(max((len(models) for _, models in configured), default=0))
            for provider, models in configured
            if index < len(models)
        ]
        routes = self._chosen or routes
        self._candidates = [
            route
            for route in routes
            if max(self._cooldowns.get(route, 0), self._cooldowns.get(route[0], 0)) <= now
        ]
        if not self._chosen and self._preferred in self._candidates:
            self._candidates.remove(self._preferred)
            self._candidates.insert(0, self._preferred)
        if not self._chosen or self._settings.hub.strategy == "balanced":
            self._candidates = self._settings.nina_core.rank(self._candidates, self._task)
        self._next()

    def _record(self, outcome):
        elapsed = int((monotonic() - self._started) * 1000)
        self._settings.hub.record(self._route, outcome == "reply")
        try:
            self._settings.nina_core.record(self._route, self._task, elapsed, outcome)
        except sqlite3.Error:
            # Preserve the provider result if local metrics cannot be written.
            return

    def _next(self):
        while self._candidates and self._attempts < 5:
            provider, model = self._candidates.pop(0)
            try:
                hub = getattr(self._settings, "hub", None)
                url, headers, payload = (
                    hub.request(provider, model, self._keys[provider], self._messages)
                    if hub
                    else cloud_request(provider, "", model, self._keys[provider], self._messages)
                )
            except ValueError:
                continue
            self._route = provider, model
            self._attempts += 1
            self._started = monotonic()
            self._transport.request(url, headers, payload, timeout_ms=30_000)
            return
        self.cancel()
        self.failed.emit("No cloud model replied. Check provider keys and quotas, then retry.")

    def _response(self, body):
        if self._route is None:
            rows = body.get("models")
            self._gemini_models = gemini_chat_models(rows if isinstance(rows, list) else [])
            self._catalog_until = monotonic() + 300
            self._plan()
            return
        provider, model = self._route
        try:
            answer = cloud_reply(
                "custom_openai_compatible" if provider.startswith("custom-") else provider, body
            )
        except ValueError:
            self._record("empty")
            self._cooldowns[self._route] = monotonic() + 60
            self._next()
            return
        self._record("reply")
        self._preferred = self._route
        if provider == "openrouter":
            reported = body.get("model")
            if isinstance(reported, str) and 0 < len(reported) <= 150 and reported.isprintable():
                model = reported
        self.cancel()
        self.answered.emit(answer, f"{provider} / {model}")

    def _failure(self, _message):
        if self._route is None:
            self._gemini_models = []
            self._catalog_until = monotonic() + 30
            self._plan()
            return
        self._record(str(self._transport.last_http_status or "network failure"))
        provider, _ = self._route
        if self._transport.last_http_status in {401, 402, 403, 429}:
            self._cooldowns[provider] = monotonic() + 60
            self._candidates = [route for route in self._candidates if route[0] != provider]
        else:
            self._cooldowns[self._route] = monotonic() + 60
        self._next()
