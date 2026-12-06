# Development Guide

## Setup

Install the desktop, AI transport and development extras:

```bash
python -m pip install -e ".[desktop,ai,dev]"
```

## Run tests

```bash
python -m pytest
```

## Naming

- Packages/files/functions/variables: `snake_case`
- Classes/protocols: `PascalCase`
- Constants: `UPPER_SNAKE_CASE`
- Tests: `test_<subject>.py`
- SPS layer directories: canonical names without numeric prefixes (for example `knowledge/`, `software_dna/`).
- SPS layer IDs and order: L1-L10 in `src/nina/sps/architecture.py`.
- Layer-owned modules: descriptive capability name under that layer's `modules/`
- Product modules: under `src/nina/modules/`
- Gateway modules: under `src/nina/model_gateway/`
- Provider-specific code: under `src/nina/integrations/ai/providers/`

## Adding a module

1. Identify whether the capability belongs to an SPS layer, a Nina product module, the Model Gateway, an integration adapter, or shared platform infrastructure.
2. Add it only to the owning package.
3. Define its public contract and dependencies before implementation.
4. Add unit tests for local behavior and contract tests for boundaries.
5. Add integration tests when it crosses packages.
6. Update the owning module README and architecture docs when ownership changes.

## Provider and credential rules

- Do not put API keys in source files, JSON/TOML config, SQLite, logs or test fixtures.
- Store secrets through `platform/security/secret_store/`; normal configuration contains only a secret reference and display metadata.
- Test routing with fake providers and deterministic health states; live credentials are not required for unit tests.
- A local-only request must never be routed to a remote provider.
- Provider errors and route traces must redact authorization data and sensitive prompt content.

## Repository hygiene

Do not commit credentials, API keys, local databases, private conversations, recordings, downloaded model weights, caches or machine-specific paths. Store runtime user data outside the repository by default.
