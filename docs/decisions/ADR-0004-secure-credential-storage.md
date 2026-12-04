# ADR-0004: OS-Backed Credential Storage

- **Status:** Accepted
- **Date:** 2026-12-04

## Context

Nina allows users to connect multiple cloud AI providers and manage multiple API keys. These credentials must not be written into repository files or ordinary application settings.

## Decision

1. Expose a Nina-owned secret-store interface under `platform/security/secret_store/`.
2. Use the operating system's credential manager through Python `keyring` for the initial desktop implementation.
3. Support approved OS-backed credential services such as Windows Credential Locker, macOS Keychain and Linux Secret Service/KWallet where available.
4. Validate the selected backend before enabling secret persistence.
5. Fail closed if no approved secure backend is available. Do not automatically fall back to plaintext or weak file-based backends.
6. Ordinary provider configuration stores only opaque secret references, key labels and masked display hints.
7. Never log or expose raw secrets, authorization headers or credential values in UI diagnostics.

## Consequences

- Credential storage is independent from the Model Gateway and provider adapters.
- Backend availability must be tested on each target OS.
- Unit tests use fake secret-store implementations and never need real API keys.
