# Ollama Adapter

Connects to a user-configured local Ollama server (default local endpoint may be offered by the UI). Owns local connection checks, installed-model discovery, model pull/list operations and chat/generation transport. It does not require a cloud API key.

The adapter implements Model Gateway contracts; it does not own routing policy.
