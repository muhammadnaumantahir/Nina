# ADR-0003: Nina-Owned AI Model Gateway and Secure Credentials

- **Status:** Accepted
- **Date:** 2026-12-04

## Context

Nina must support local Ollama models and multiple cloud AI providers, API keys, model selection, configurable routing and controlled fallback. The design must avoid coupling Nina to one provider or an external routing product.

## Decision

1. Add `src/nina/model_gateway/` as an independent Nina subsystem, outside the SPS ten-layer count.
2. Keep provider-neutral contracts, provider registry, model registry, routing engine, routing profiles, fallback policies, health monitoring and request tracking inside the gateway.
3. Keep concrete provider adapters under `src/nina/integrations/ai/providers/`.
4. Provide a dedicated Ollama adapter for local model discovery, pull/list and inference.
5. Provide an OpenAI-compatible adapter for services that actually implement the required compatibility surface, plus dedicated Anthropic and Google Gemini adapters.
6. The Brain consumes the Model Gateway through a Nina-owned contract. Product modules do not import concrete vendor SDKs.
7. Keep API keys in the OS credential manager via a Nina-owned secret-store boundary. Persist only opaque secret references and non-secret metadata in ordinary configuration.
8. If an approved OS-backed credential store is unavailable, fail closed for cloud-key persistence. Never silently use plaintext files.
9. Use Local First as the recommended initial routing profile. Cloud fallback is opt-in and must pass SPS L2 Governance/privacy rules; a local-only request never reaches a cloud provider.
10. Do not introduce a required dependency on FreeLLMAPI, OmniRoute or another external gateway.

## Consequences

- Users can configure Ollama and multiple API providers through one desktop workspace.
- Provider adapters and routing logic can evolve independently of the Brain, SPS and QML UI.
- Provider compatibility differences remain isolated in their adapters/profiles.
- Tests can cover routing policies without requiring live provider credentials.
- The initial implementation must validate secure keyring availability and must not log secret material.
