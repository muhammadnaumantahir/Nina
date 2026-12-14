"""Qt face of the settings: exposed to QML as ``Settings``."""
from __future__ import annotations

from PySide6.QtCore import Property, QObject, Signal, Slot

from nina import __version__
from nina.platform.security.secret_store import SecretStore, SecretStoreUnavailable, mask

from .provider_catalog import load_profiles, load_providers
from .settings import SettingsStore


class SettingsController(QObject):
    valuesChanged = Signal()
    changed = Signal(str)  # key that changed; used to apply settings live
    keyStateChanged = Signal()

    def __init__(self, store: SettingsStore, secrets: SecretStore, data_folder: str = "", parent=None):
        super().__init__(parent)
        self._store = store
        self._secrets = secrets
        self._folder = data_folder
        self._providers = load_providers()
        self._profiles = load_profiles()
        self._key_error = ""

    # ---- read-only info -------------------------------------------------
    @Property("QVariantMap", notify=valuesChanged)
    def values(self):
        return self._store.all()

    @Property("QVariantList", constant=True)
    def providers(self):
        return self._providers

    @Property("QVariantList", constant=True)
    def profiles(self):
        return self._profiles

    @Property(str, constant=True)
    def dataFolder(self) -> str:
        return self._folder

    @Property(str, constant=True)
    def version(self) -> str:
        return __version__

    @Property(bool, constant=True)
    def settingsRecovered(self) -> bool:
        return self._store.recovered

    @Property("QVariantMap", notify=valuesChanged)
    def currentProvider(self):
        pid = self._store.get("ai.providerId")
        return next((p for p in self._providers if p["provider_id"] == pid), {})

    # ---- values ---------------------------------------------------------
    @Slot(str, "QVariant", result=bool)
    def set(self, key: str, value) -> bool:
        before = self._store.get(key) if key in self._store.all() else None
        if not self._store.set(key, value):
            return False
        if self._store.get(key) != before:
            self.valuesChanged.emit()
            self.changed.emit(key)
            if key == "ai.providerId":
                self._set_key_error("")
                self.keyStateChanged.emit()
        return True

    # ---- API key (OS credential manager only) ---------------------------
    @Property(bool, constant=True)
    def secureStorageAvailable(self) -> bool:
        return self._secrets.available

    @Property(bool, notify=keyStateChanged)
    def hasApiKey(self) -> bool:
        return self._entry() is not None

    @Property(str, notify=keyStateChanged)
    def keyHint(self) -> str:
        e = self._entry()
        return e["hint"] if e else ""

    @Property(str, notify=keyStateChanged)
    def keyError(self) -> str:
        return self._key_error

    def _entry(self):
        return self._store.get("ai.keys").get(self._store.get("ai.providerId"))

    def _set_key_error(self, msg: str) -> None:
        if msg != self._key_error:
            self._key_error = msg
            self.keyStateChanged.emit()

    @Slot(str, result=bool)
    def saveApiKey(self, secret: str) -> bool:
        pid = self._store.get("ai.providerId")
        secret = secret.strip()
        if not pid:
            self._set_key_error("Choose a provider first.")
            return False
        if not secret:
            self._set_key_error("Enter a key to save.")
            return False
        ref = f"nina/ai/{pid}"
        try:
            self._secrets.set(ref, secret)
        except SecretStoreUnavailable as exc:
            self._set_key_error(str(exc))
            return False
        keys = self._store.get("ai.keys")
        keys[pid] = {"ref": ref, "hint": mask(secret)}
        self._store.set("ai.keys", keys)
        self._key_error = ""
        self.valuesChanged.emit()
        self.keyStateChanged.emit()
        self.changed.emit("ai.keys")
        return True

    @Slot()
    def clearApiKey(self) -> None:
        pid = self._store.get("ai.providerId")
        entry = self._entry()
        if not entry:
            return
        try:
            self._secrets.delete(entry["ref"])
        except SecretStoreUnavailable as exc:
            self._set_key_error(str(exc))
            return  # keep the reference: the secret may still exist
        keys = self._store.get("ai.keys")
        keys.pop(pid, None)
        self._store.set("ai.keys", keys)
        self._key_error = ""
        self.valuesChanged.emit()
        self.keyStateChanged.emit()
        self.changed.emit("ai.keys")
