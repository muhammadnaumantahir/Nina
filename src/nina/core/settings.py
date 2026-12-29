"""Application settings: validated, persisted as JSON, applied live.

``SettingsStore`` is pure Python (no Qt). Secrets are never stored here: AI
credentials go to the OS credential manager and only a reference and masked
hint are kept (see AGENTS.md).
"""
from __future__ import annotations

import json
import os
import tempfile
from pathlib import Path

RETENTION_CHOICES = (0, 7, 30, 90, 365)  # days; 0 keeps everything


def _bool(v):
    if not isinstance(v, bool):
        raise ValueError("expected true/false")
    return v


def _text(max_len=300):
    def check(v):
        if not isinstance(v, str):
            raise ValueError("expected text")
        v = v.strip()
        if len(v) > max_len:
            raise ValueError("too long")
        return v

    return check


def _float(lo, hi):
    def check(v):
        if isinstance(v, bool) or not isinstance(v, (int, float)):
            raise ValueError("expected a number")
        return round(max(lo, min(hi, float(v))), 2)

    return check


def _choice(options):
    def check(v):
        if v not in options:
            raise ValueError("not an allowed value")
        return v

    return check


def _url(v):
    v = _text(300)(v)
    if v and not (v.lower().startswith(("http://", "https://")) and len(v.split("://", 1)[1]) > 0 and " " not in v):
        raise ValueError("must be an http(s) address")
    return v


def _keys(v):
    """{provider_id: {"ref": str, "hint": str}}: references only, never secrets."""
    if not isinstance(v, dict):
        raise ValueError("expected a mapping")
    out = {}
    for pid, entry in v.items():
        if isinstance(pid, str) and isinstance(entry, dict):
            out[pid] = {
                "ref": str(entry.get("ref", "")), "hint": str(entry.get("hint", "")),
                "endpoint": str(entry.get("endpoint", "")),
            }
    return out


def _provider_configs(value):
    if not isinstance(value, dict):
        raise ValueError("expected provider settings")
    return {
        _text(100)(key): {"model": _text(200)(row.get("model", "")),
                          "baseUrl": _url(row.get("baseUrl", ""))}
        for key, row in value.items() if isinstance(row, dict)
    }


def _disabled_providers(value):
    if not isinstance(value, dict):
        raise ValueError("expected disabled providers")
    return {
        key: {"disabled": True}
        for key, entry in value.items()
        if isinstance(key, str) and isinstance(entry, dict) and entry.get("disabled") is True
    }


# key -> (default, validator)
SCHEMA = {
    "memory.enabled": (True, _bool),
    "memory.historyRecall": (False, _bool),
    "voice.language": ("auto", _choice(("auto", "en", "ur"))),
    "voice.neural": (True, _bool),
    "voice.followup": (False, _bool),
    "memory.notes": ("", _text(4000)),
    "ai.lowMemory": (False, _bool),
    "ai.visionModel": ("", _text(200)),
    "ai.codingModel": ("", _text(200)),
    "ai.urduModel": ("", _text(200)),
    "ai.localBackup": ("", _text(200)),
    "ai.localPreference": ("", _text(500)),
    "voice.whisperModel": ("", _text(1024)),
    "voice.inputDevice": ("", _text(500)),
    "voice.outputDevice": ("", _text(500)),
    "voice.speakReplies": (True, _bool),
    "voice.speechRate": (1.0, _float(0.5, 2.0)),
    "voice.muteOnStart": (False, _bool),
    "ai.providerId": ("", _text(100)),
    "ai.baseUrl": ("", _url),
    "ai.model": ("", _text(200)),
    "ai.routingProfile": ("local_first", _text(100)),
    "ai.allowRemoteFallback": (False, _bool),
    "ai.keys": ({}, _keys),
    "ai.autoDisabled": ({}, _disabled_providers),
    "ai.providerConfigs": ({}, _provider_configs),
    "ai.cloudApproved": (False, _bool),
    "general.onboardingDone": (False, _bool),
    "general.reduceMotion": (False, _bool),
    "general.showShortcutHints": (True, _bool),
    "general.historyRetentionDays": (0, _choice(RETENTION_CHOICES)),
}


def defaults() -> dict:
    return {k: (dict(v[0]) if isinstance(v[0], dict) else v[0]) for k, v in SCHEMA.items()}


class SettingsStore:
    def __init__(self, path: str | Path | None = None):
        self._path = Path(path) if path is not None else None
        self._values = defaults()
        self.recovered = False  # True when an unreadable file was set aside
        self._load()

    def _load(self) -> None:
        if self._path is None or not self._path.exists():
            return
        try:
            raw = json.loads(self._path.read_text(encoding="utf-8"))
            if not isinstance(raw, dict):
                raise ValueError("not an object")
        except (OSError, ValueError):
            self.recovered = True
            try:
                self._path.replace(self._path.with_suffix(".json.bak"))
            except OSError:
                pass
            return
        for key, (_, check) in SCHEMA.items():  # unknown keys dropped, invalid values fall back to defaults
            if key in raw:
                try:
                    self._values[key] = check(raw[key])
                except ValueError:
                    pass

    def get(self, key: str):
        v = self._values[key]
        return {k: dict(e) for k, e in v.items()} if isinstance(v, dict) else v  # copy: callers must use set()

    def all(self) -> dict:
        return {k: (dict(v) if isinstance(v, dict) else v) for k, v in self._values.items()}

    def set(self, key: str, value) -> bool:
        """Validate and persist; returns False (and changes nothing) for unknown keys or invalid values."""
        return self.update({key: value})

    def update(self, changes: dict) -> bool:
        """Validate the whole update before applying one atomic settings write."""
        try:
            clean = {key: SCHEMA[key][1](value) for key, value in changes.items()}
        except (KeyError, ValueError):
            return False
        if any(self._values[key] != value for key, value in clean.items()):
            previous = self._values.copy()
            self._values.update(clean)
            try:
                self._save()
            except OSError:
                self._values = previous
                return False
        return True

    def _save(self) -> None:
        if self._path is None:
            return
        self._path.parent.mkdir(parents=True, exist_ok=True)
        fd, tmp = tempfile.mkstemp(dir=self._path.parent, prefix=".settings-", suffix=".tmp")
        try:
            with os.fdopen(fd, "w", encoding="utf-8") as f:
                json.dump(self._values, f, indent=2, sort_keys=True)
            os.replace(tmp, self._path)  # atomic: a crash never leaves a half-written file
        except OSError:
            try:
                os.unlink(tmp)
            except OSError:
                pass
