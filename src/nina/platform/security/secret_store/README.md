# Secure Secret Store

Provides a Nina-owned interface for storing, retrieving, listing metadata for and deleting provider credentials.

## Rules

- Store API keys and refresh tokens in the operating system credential manager, not JSON, TOML, SQLite, logs or source control.
- Keep only a non-secret `secret_ref`, provider ID, key label and masked display hint in ordinary application configuration.
- Mask secrets in every UI and diagnostic output.
- Never log authorization headers or raw credential values.
- If no supported secure credential backend is available, fail closed for saving cloud credentials. Do not silently fall back to plaintext storage.
- Provider adapters receive secrets only for the duration and scope needed to make a request.

The initial desktop implementation may use Python `keyring` to access Windows Credential Locker, macOS Keychain and Linux Secret Service/KWallet where available. The backend must be checked at startup; an insecure or unavailable backend must not be treated as secure.
