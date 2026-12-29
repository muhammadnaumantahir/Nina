"""Qt face of the settings: exposed to QML as ``Settings``."""

from __future__ import annotations

from dataclasses import asdict

from PySide6.QtCore import Property, QObject, QUrl, Signal, Slot

from nina import __version__
from nina.model_gateway.routing_engine.cloud_auto import AUTO_MODELS
from nina.platform.security.secret_store import SecretStore, SecretStoreUnavailable, mask
from nina.sps.layers.knowledge.modules.context_retrieval.personal_memory import MEMORY_TYPES
from nina.sps.layers.software_dna import DNA_COMPONENTS

from .model_hub import ModelHub
from .provider_catalog import load_profiles, load_providers
from .settings import SettingsStore


class SettingsController(QObject):
    valuesChanged = Signal()
    changed = Signal(str)  # key that changed; used to apply settings live
    keyStateChanged = Signal()

    def __init__(
        self, store: SettingsStore, secrets: SecretStore, data_folder: str = "", parent=None
    ):
        super().__init__(parent)
        self._store = store
        self._startup_model = store.get("voice.whisperModel")
        self._secrets = secrets
        self._folder = data_folder
        self._core = None
        self._providers = load_providers()
        self._profiles = load_profiles()
        self._key_error = ""
        self._hub = ModelHub(self, self)

    @Property(QObject, constant=True)
    def hub(self):
        return self._hub

    @property
    def nina_core(self):
        if self._core is None:
            from nina.application.nina_core import NinaCore
            self._core = NinaCore(self._folder, self)
        return self._core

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

    @Property("QVariantList", constant=True)
    def memoryTypes(self):
        return [asdict(memory_type) for memory_type in MEMORY_TYPES]

    @Property("QVariantList", constant=True)
    def dnaComponents(self):
        return [asdict(component) for component in DNA_COMPONENTS]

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

    @Property(str, constant=True)
    def startupSpeechModel(self):
        return self._startup_model

    @Slot(QUrl, result=bool)
    def selectSpeechModel(self, url):
        from pathlib import Path

        if not url.isLocalFile() or url.host():
            return False
        path = Path(url.toLocalFile())
        try:
            if not path.is_absolute() or path.suffix.lower() != ".bin" or not path.is_file():
                return False
            if not path.stat().st_size:
                return False
        except (OSError, ValueError):
            return False
        return self.set("voice.whisperModel", str(path))

    # ---- values ---------------------------------------------------------
    @Slot(str, "QVariant", result=bool)
    def set(self, key: str, value) -> bool:
        before = self._store.all()
        if key not in before:
            return False
        if key == "ai.providerId":
            if not isinstance(value, str) or (
                value and value not in {row["provider_id"] for row in self._providers}
            ):
                return False
            if value != before[key]:
                profiles = self._store.get("ai.providerConfigs")
                if before[key]:
                    profiles[before[key]] = {
                        "model": before["ai.model"],
                        "baseUrl": before["ai.baseUrl"],
                    }
                selected = profiles.get(value, {})
                changes = {
                    key: value,
                    "ai.providerConfigs": profiles,
                    "ai.cloudApproved": False,
                    "ai.model": selected.get("model", ""),
                    "ai.baseUrl": selected.get("baseUrl", ""),
                }
            else:
                return True
        elif key in {"ai.model", "ai.baseUrl"} and value != before[key]:
            changes = {key: value, "ai.cloudApproved": False}
        elif key == "ai.cloudApproved" and value is True:
            if self.currentProvider.get("provider_type") != "cloud":
                return False
            changes = {key: value}
        elif key in {"ai.keys", "ai.providerConfigs", "ai.autoDisabled"}:
            return False
        else:
            changes = {key: value}

        if not self._store.update(changes):
            return False
        updated = self._store.all()
        changed_keys = [item for item in changes if updated[item] != before[item]]
        if changed_keys:
            self.valuesChanged.emit()
            for item in changed_keys:
                self.changed.emit(item)
            if key == "ai.providerId":
                self._set_key_error("")
                self.keyStateChanged.emit()
        return True

    def api_key_for_active_provider(self) -> str:
        """Backend only; never exposed to QML."""
        return self.api_key_for_provider(self._store.get("ai.providerId"))

    def api_key_for_provider(self, pid: str) -> str:
        """Retrieve a key under its own provider namespace."""
        entry = self._store.get("ai.keys").get(pid)
        if entry is None:
            return ""
        # Constrain lookup to this exact provider; a tampered JSON reference cannot
        # borrow another provider's credential.
        if pid == "custom_openai_compatible" and (
            not entry.get("endpoint") or entry["endpoint"] != self._store.get("ai.baseUrl")
        ):
            raise SecretStoreUnavailable("The saved key belongs to a different endpoint.")
        if entry["ref"] != f"nina/ai/{pid}":
            raise SecretStoreUnavailable("Reset this provider's API key in Settings.")
        return self._secrets.get(entry["ref"]) or ""

    # ---- API key (OS credential manager only) ---------------------------
    @Property("QVariantList", notify=valuesChanged)
    def autoProviders(self):
        keys = self._store.get("ai.keys")
        disabled = self._store.get("ai.autoDisabled")
        names = {row["provider_id"]: row["display_name"] for row in self._providers}
        return [
            {
                "id": pid,
                "label": names.get(pid, pid),
                "configured": pid in keys,
                "enabled": pid in keys and pid not in disabled,
            }
            for pid in AUTO_MODELS
        ]

    @Slot(str, bool, result=bool)
    def setAutoProviderEnabled(self, pid, enabled):
        if (
            self._store.get("ai.providerId") != "cloud_auto"
            or pid not in AUTO_MODELS
            or pid not in self._store.get("ai.keys")
        ):
            return False
        disabled = self._store.get("ai.autoDisabled")
        if enabled:
            disabled.pop(pid, None)
        else:
            disabled[pid] = {"disabled": True}
        if not self._store.set("ai.autoDisabled", disabled):
            return False
        self.valuesChanged.emit()
        self.changed.emit("ai.autoDisabled")
        return True

    @Slot(str, str, result=bool)
    def saveAutoProviderKey(self, pid, secret):
        if self._store.get("ai.providerId") != "cloud_auto" or pid not in AUTO_MODELS:
            return False
        from nina.integrations.ai.providers.cloud import cloud_request

        try:
            cloud_request(
                pid, "", "validation", secret.strip(), [{"role": "user", "content": "check"}]
            )
        except ValueError as error:
            self._set_key_error(str(error))
            return False
        return self._save_key(pid, secret)

    @Slot(str)
    def removeAutoProviderKey(self, pid):
        if self._store.get("ai.providerId") == "cloud_auto" and pid in AUTO_MODELS:
            self._clear_key(pid)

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
        return self._save_key(pid, secret)

    def _save_key(self, pid, secret):
        secret = secret.strip()
        if not pid:
            self._set_key_error("Choose a provider first.")
            return False
        if not secret:
            self._set_key_error("Enter a key to save.")
            return False
        endpoint = self._store.get("ai.baseUrl") if pid == "custom_openai_compatible" else ""
        if pid == "custom_openai_compatible":
            from nina.integrations.ai.providers.cloud import cloud_request

            try:
                cloud_request(
                    pid, endpoint, "model", secret, [{"role": "user", "content": "check"}]
                )
            except ValueError as error:
                self._set_key_error(str(error))
                return False
        ref = f"nina/ai/{pid}"
        try:
            self._secrets.set(ref, secret)
        except SecretStoreUnavailable as exc:
            self._set_key_error(str(exc))
            return False
        keys = self._store.get("ai.keys")
        keys[pid] = {"ref": ref, "hint": mask(secret), "endpoint": endpoint}
        self._store.set("ai.keys", keys)
        self._key_error = ""
        self.valuesChanged.emit()
        self.keyStateChanged.emit()
        self.changed.emit("ai.keys")
        return True

    @Slot()
    def clearApiKey(self) -> None:
        self._clear_key(self._store.get("ai.providerId"))

    def _clear_key(self, pid):
        keys = self._store.get("ai.keys")
        entry = keys.get(pid)
        if not entry:
            return
        try:
            if entry["ref"] == f"nina/ai/{pid}":
                self._secrets.delete(entry["ref"])
        except SecretStoreUnavailable as exc:
            self._set_key_error(str(exc))
            return  # keep the reference: the secret may still exist
        keys.pop(pid, None)
        self._store.set("ai.keys", keys)
        self._key_error = ""
        self.valuesChanged.emit()
        self.keyStateChanged.emit()
        self.changed.emit("ai.keys")
