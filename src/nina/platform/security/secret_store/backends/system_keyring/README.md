# System Keyring Backend

Adapter boundary for the operating system's credential manager through Python `keyring`. Validate that the selected backend is an approved OS-backed credential manager before enabling cloud-key persistence. Do not enable plaintext or alternate weak backends as an automatic fallback.
