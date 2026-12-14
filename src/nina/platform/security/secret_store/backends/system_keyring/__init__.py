"""Secret store backed by the OS credential manager through ``keyring``.

Windows Credential Locker, macOS Keychain and Linux Secret Service/KWallet are
accepted. The ``fail`` and ``null`` backends and any plaintext/file backends
(``keyrings.alt``) are rejected, so the store reports itself unavailable instead
of silently weakening storage.
"""
from __future__ import annotations

from nina.platform.security.secret_store import SecretStore, SecretStoreUnavailable

SERVICE = "Nina"
_REJECTED_MODULES = ("keyring.backends.fail", "keyring.backends.null", "keyrings.alt")


def _is_secure(backend) -> bool:
    module = type(backend).__module__
    if module.startswith(_REJECTED_MODULES) or "plaintext" in type(backend).__name__.lower():
        return False
    members = getattr(backend, "backends", None)  # ChainerBackend: secure if any viable member is
    if members is not None and module.startswith("keyring.backends.chainer"):
        return any(_is_secure(b) for b in members)
    return True


class KeyringSecretStore(SecretStore):
    def __init__(self, backend=None, service: str = SERVICE):
        self._service = service
        self._backend = backend
        self._available: bool | None = None

    def _resolve(self):
        if self._backend is None:
            import keyring

            self._backend = keyring.get_keyring()
        return self._backend

    @property
    def available(self) -> bool:
        if self._available is None:
            try:
                self._available = _is_secure(self._resolve())
            except Exception:
                self._available = False
        return self._available

    def _require(self):
        if not self.available:
            raise SecretStoreUnavailable("No secure credential storage is available on this system.")
        return self._resolve()

    def set(self, ref: str, secret: str) -> None:
        backend = self._require()
        try:
            backend.set_password(self._service, ref, secret)
        except Exception as exc:  # never include the secret in the message
            raise SecretStoreUnavailable("The system credential store rejected the request.") from exc

    def get(self, ref: str) -> str | None:
        backend = self._require()
        try:
            return backend.get_password(self._service, ref)
        except Exception as exc:
            raise SecretStoreUnavailable("The system credential store could not be read.") from exc

    def delete(self, ref: str) -> None:
        backend = self._require()
        try:
            backend.delete_password(self._service, ref)
        except Exception as exc:
            # keyring raises PasswordDeleteError when the entry does not exist
            if type(exc).__name__ != "PasswordDeleteError":
                raise SecretStoreUnavailable("The system credential store rejected the request.") from exc
