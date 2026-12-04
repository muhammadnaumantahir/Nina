# Nina

Nina is a desktop-first, voice-first personal AI assistant built on the Self-Programming System (SPS) ten-layer architecture.

## Platform decision

**V1 platform: Desktop application.** The primary interface is built with **PySide6 + Qt Quick/QML**, using a Python application backend and Qt Multimedia for microphone capture, audio playback and device handling. The UI is presentation-only; voice, conversation, SPS and provider logic stay in independent modules.

A Web UI is not part of V1. The boundaries remain UI-independent so another client can be added later without rewriting the SPS framework or Brain.

## AI Provider & Model Gateway

Nina owns a provider-neutral **Model Gateway** for local and cloud AI access. It is independent from SPS and from the Brain boundary.

Initial provider integration structure:
- **Ollama** for local model discovery, management and inference.
- **OpenAI-compatible APIs** for compatible services such as OpenAI, Groq, OpenRouter, Together AI, DeepSeek, Mistral and custom compatible endpoints, subject to per-provider feature compatibility.
- **Dedicated adapters** for Anthropic and Google Gemini APIs.

The gateway includes provider registry, model registry, routing engine, routing profiles, fallback policies, health monitoring and request tracking. It is a Nina-owned subsystem, not a dependency on FreeLLMAPI, OmniRoute or another external gateway.

The recommended default routing profile is **Local First**. Remote fallback is disabled unless the user explicitly enables it and SPS Governance/privacy rules permit it. API keys are stored through the operating system credential manager; ordinary configuration stores only opaque secret references and non-sensitive metadata.

## First milestone

The first demonstrable milestone is a real desktop voice assistant:

1. Capture microphone audio.
2. Transcribe speech through a replaceable speech-to-text adapter.
3. Route the turn through Nina's conversation service and the SPS runtime.
4. Generate a response through the replaceable Brain boundary and Model Gateway.
5. Synthesize and play the response through a replaceable text-to-speech adapter.
6. Display live listening, thinking, speaking, transcript, mute and interruption states in the desktop UI.

This is a real voice pipeline, not a simulated UI. Provider/model configuration is managed through the Model Gateway.

## Architecture boundaries

- `sps/`: the canonical ten-layer framework, its contracts and cross-layer runtime.
- `brain/`: replaceable reasoning/model boundary. The Brain is explicitly outside the ten SPS layers.
- `model_gateway/`: provider-neutral model catalog, routing, fallback, health and request tracking.
- `modules/`: Nina product capabilities such as voice assistant and conversation. These can use multiple SPS layers.
- `interfaces/desktop/`: PySide6 + Qt Quick/QML presentation and interaction. UI code does not own business logic.
- `integrations/`: concrete adapters for AI, STT, TTS, audio and operating-system services.
- `platform/`: shared technical services, including secure credential storage.
- `tests/`: unit, contract, integration and acceptance tests.
- `docs/`: architecture decisions and development documentation.

## Canonical SPS layers

The names and responsibilities below follow the SPS-CA architecture:

| Layer | Canonical name | Responsibility |
|---|---|---|
| L1 | Software DNA | Contracts, invariants, capability shape and system identity |
| L2 | Governance | Risk, authorization, policy, approval and rollback gates |
| L3 | Cognitive | Reasoning, intent interpretation, planning and Brain integration |
| L4 | Knowledge | Project facts, code context, snapshots and validation knowledge |
| L5 | Experience | Execution outcomes, disagreements, traces and feedback evidence |
| L6 | Meta-Learning | Capability evaluation, strategy selection and learning from evidence |
| L7 | Adaptation | Environment-specific adaptation and controlled behavioral adjustment |
| L8 | Evolution | Growth decisions, capability evolution and governed self-programming |
| L9 | Verification | Validation, testing, sandbox checks and evidence quality |
| L10 | Execution | Authorized actions, execution adapters and delivery |

Layers are the top-level SPS modules. Each layer owns its own modules, submodules and components. Cross-layer orchestration belongs to the SPS runtime; it is not an extra layer.

## Module hierarchy

- Layer package: `knowledge/` under `src/nina/sps/layers/`.
- Layer-owned module: `modules/code_knowledge_graph/`.
- Submodules and components live inside their owning module.
- Product modules live under `src/nina/modules/` and are not forced into one SPS layer.
- Model Gateway, Brain, UI, platform services and provider integrations remain separate subsystems.

## Initial implementation status

The repository scaffold establishes boundaries and package locations only. Placeholder packages are not implemented capabilities. Implementation proceeds incrementally, beginning with the desktop shell and end-to-end voice conversation, while the Model Gateway and SPS contracts are developed and tested alongside it.

## Naming conventions

- Python packages and modules: `snake_case`
- Classes and protocols: `PascalCase`
- Functions and variables: `snake_case`
- Constants: `UPPER_SNAKE_CASE`
- SPS layer folders: canonical names without numeric prefixes.
- SPS layer IDs and ordering: authoritative in `src/nina/sps/architecture.py` as L1-L10.
- Layer-owned modules: descriptive capability names under each layer's `modules/`.
- Product modules: descriptive names under `src/nina/modules/`.
- Tests: `test_<subject>.py`

## Development

Python packaging and developer commands are defined in `pyproject.toml`. Install desktop, AI transport and development extras with `python -m pip install -e ".[desktop,ai,dev]"`. Keep runtime state, recordings, downloaded models, credentials and local databases out of Git. See `docs/architecture/README.md` before adding a new module or dependency.
