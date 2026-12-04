# AI Provider Adapters

Concrete AI transport adapters live here and implement the provider-neutral contracts defined by `nina.model_gateway`.

## Initial adapters

- `ollama/` — local Ollama server and local model discovery/inference.
- `openai_compatible/` — configurable OpenAI-compatible API transport for services that actually implement the expected compatibility surface.
- `anthropic/` — Anthropic-specific Messages API adapter.
- `google_gemini/` — Google Gemini-specific adapter.

Provider profiles and endpoint metadata must not contain secrets. API credentials are resolved through the secure secret-store interface at runtime. Do not assume every provider supports the same API features.
