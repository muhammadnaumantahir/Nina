# Nina Model Gateway

The Model Gateway is Nina's independent, provider-neutral AI connectivity and routing subsystem. It is not an SPS layer and is not a third-party gateway dependency.

## Responsibilities

- Register and discover configured AI providers.
- Maintain a unified catalog of local and remote models.
- Normalize provider requests and responses behind stable contracts.
- Select providers/models using explicit routing profiles and rules.
- Apply timeouts, retries, rate-limit handling and permitted fallbacks.
- Report provider health and request metadata.
- Reference credentials in the secure secret store without owning or exposing secret values.

## Modules

- `contracts/` — provider, model, request, response and routing contracts.
- `provider_registry/` — configured provider registrations and adapter lookup.
- `model_registry/` — normalized model metadata and capability catalog.
- `routing_engine/` — deterministic route selection and dispatch coordination.
- `routing_profiles/` — local-first, balanced, cloud-first and user-defined profiles.
- `fallback_policies/` — retry, timeout, rate-limit and failover policies.
- `health_monitor/` — provider/model availability and health snapshots.
- `request_tracking/` — non-secret request metadata, selected route, latency and usage records.

## Architectural boundaries

- The Brain consumes the Model Gateway through a Nina-owned contract.
- Concrete provider adapters live under `integrations/ai/providers/`.
- API secrets are stored by `platform/security/secret_store/`; regular config stores only non-secret references.
- The gateway does not own conversation history, user memory or SPS governance.
- L2 Governance and privacy policy must authorize remote routing; a local-first profile must never silently send data to a cloud provider.

## Initial routing profiles

Profile templates live in `config/ai_gateway/routing_profiles/`. Local-first is the recommended default. Its remote fallback is disabled unless the user explicitly enables an approved policy.
