"""Nina-owned secret store interface (see AGENTS.md).

Secrets (API keys) live only in an OS-backed credential manager. Ordinary
settings keep an opaque reference and a masked hint, never the value. If no
secure backend exists, saving fails closed; there is no plaintext fallback.
"""
from __future__ import annotations

from abc import ABC, abstractmethod


class SecretStoreUnavailable(RuntimeError):
    """No secure credential backend is available, or it rejected the operation."""


def mask(secret: str) -> str:
    """Display hint that never reveals more than the last four characters of long secrets."""
    secret = secret.strip()
    tail = secret[-4:] if len(secret) >= 12 else ""
    return "••••" + tail


class SecretStore(ABC):
    @property
    @abstractmethod
    def available(self) -> bool:
        """True only when a secure backend is usable."""

    @abstractmethod
    def set(self, ref: str, secret: str) -> None: ...

    @abstractmethod
    def get(self, ref: str) -> str | None: ...

    @abstractmethod
    def delete(self, ref: str) -> None:
        """Remove a secret; missing refs are ignored."""


class InMemorySecretStore(SecretStore):
    """Test double; never use for real credentials."""

    def __init__(self, available: bool = True):
        self._available = available
        self._data: dict[str, str] = {}

    @property
    def available(self) -> bool:
        return self._available

    def _check(self) -> None:
        if not self._available:
            raise SecretStoreUnavailable("No secure credential storage is available.")

    def set(self, ref: str, secret: str) -> None:
        self._check()
        self._data[ref] = secret

    def get(self, ref: str) -> str | None:
        self._check()
        return self._data.get(ref)

    def delete(self, ref: str) -> None:
        self._check()
        self._data.pop(ref, None)
