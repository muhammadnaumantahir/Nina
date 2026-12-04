# Development Guide

## Setup

Use a supported Python version declared in `pyproject.toml`. Install the desktop extra and development tools when beginning UI implementation:

```bash
python -m pip install -e ".[desktop,dev]"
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
- Provider-specific code: under `src/nina/integrations/`

## Adding a module

1. Identify whether the capability belongs to an SPS layer, is a Nina product module, is an integration adapter, or is shared platform infrastructure.
2. Add it only to the owning package.
3. Define its public contract and dependencies before implementation.
4. Add unit tests for local behavior and contract tests for boundaries.
5. Add integration tests when it crosses packages.
6. Update the owning layer/module README and architecture docs when ownership changes.

## Repository hygiene

Do not commit credentials, API keys, local databases, private conversations, recordings, downloaded model weights, caches or machine-specific paths. Store runtime user data outside the repository by default.
