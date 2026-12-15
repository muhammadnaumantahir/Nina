# Nina Architecture

## 1. Top-level ownership

| Area | Owns | Must not own |
|---|---|---|
| `sps/` | Canonical ten layers, contracts and SPS runtime | Desktop UI, concrete AI vendors, audio-device implementations |
| `brain/` | Replaceable reasoning/model boundary | SPS layer identity or product UI |
| `model_gateway/` | Provider/model registry, route selection, fallback, health and request metadata | Conversation memory, raw credential storage or SPS governance decisions |
| `modules/` | User-facing product capabilities such as voice and conversation | Duplicated SPS policy, registry or verification logic |
| `interfaces/desktop/` | PySide6 + Qt Quick/QML windows, views, widgets, themes and assets | Conversation reasoning, gateway routing or provider orchestration |
| `integrations/` | Concrete AI/STT/TTS/audio/OS adapters | Product workflow decisions |
| `platform/` | Configuration, event bus, logging, persistence, DI, diagnostics and security primitives | Domain-specific assistant behavior |
| `tests/` | Unit, contract, integration and acceptance verification | Runtime product behavior |
| `docs/` | Architecture decisions, development guidance and module ownership | Runtime configuration or private user data |

## 2. SPS layer hierarchy

Each SPS layer is a top-level component. Its owned sub-components live in its existing `modules/` directory; complex sub-components may own smaller packages. Use `snake_case` keys and PascalCase Python types. Keep numeric IDs and human-facing names in the manifest or UI, not in folder names. Add nesting only where there is a real responsibility boundary.

Canonical names are immutable identifiers:
1. L1 — Software DNA
2. L2 — Governance
3. L3 — Cognitive
4. L4 — Knowledge
5. L5 — Experience
6. L6 — Meta-Learning
7. L7 — Adaptation
8. L8 — Evolution
9. L9 — Verification
10. L10 — Execution

The authoritative code manifest is `src/nina/sps/architecture.py`. Layer folders use their canonical names without numeric prefixes. Stable IDs remain L1-L10 in the manifest.

## 3. Brain boundary

The Brain is a replaceable reasoning subsystem at `src/nina/brain/`, deliberately outside the ten-layer count. L3 integrates with the Brain through an explicit port/contract. The Brain uses the Model Gateway for provider/model access. Concrete model clients belong under `src/nina/integrations/ai/providers/`; switching a provider must not change the SPS layer structure.

## 4. Model Gateway

The Model Gateway at `src/nina/model_gateway/` is Nina-owned infrastructure for unified local and cloud model access. It is not an SPS layer and does not depend on a third-party routing server.

### Modules

- `contracts/` — provider, model, request, response, capability, route and usage contracts.
- `provider_registry/` — configured providers, adapter registration and non-secret credential references.
- `model_registry/` — unified local/cloud model catalog and model capability metadata.
- `routing_engine/` — deterministic, explainable provider/model selection.
- `routing_profiles/` — Local First, Balanced, Cloud First and custom profiles.
- `fallback_policies/` — bounded retry, timeout, rate-limit and failover behavior.
- `health_monitor/` — provider and model availability.
- `request_tracking/` — non-secret route, latency, usage and fallback metadata.

### Initial provider adapter layout

Concrete adapters implement gateway contracts under `src/nina/integrations/ai/providers/`:

- `ollama/` — local Ollama connection, model discovery, model pull and inference.
- `openai_compatible/` — configurable transport for providers implementing the expected compatibility surface. Initial examples: OpenAI, Groq, OpenRouter, Together AI, DeepSeek, Mistral and custom compatible endpoints. Compatibility is verified per provider; feature support is not assumed identical.
- `anthropic/` — dedicated Anthropic adapter.
- `google_gemini/` — dedicated Google Gemini adapter.

Provider/model metadata is configurable and extensible. API keys never live in provider catalog files or routing profiles.

### Routing behavior

- **Local First** is the recommended default and prefers configured local models.
- Local-only requests never fall back to cloud.
- Remote fallback is disabled unless the user enables it and SPS L2 Governance/privacy rules allow the request.
- Balanced and Cloud First profiles still respect privacy restrictions, user permissions and configured budget limits.
- Route decisions should be explainable: chosen provider/model, active profile and fallback reason are recorded without storing secrets.

Nina does not require FreeLLMAPI or OmniRoute. A future adapter may be added for a compatible external service, but the gateway and routing policy remain Nina-owned.

## 5. Secure credential storage

The secure secret-store boundary is `src/nina/platform/security/secret_store/`.

- Store API keys and refresh tokens in the operating system credential manager.
- Keep only opaque secret references, provider IDs, key labels and masked display hints in ordinary configuration.
- Never store raw secrets in JSON, TOML, SQLite, logs, screenshots or Git.
- Never log authorization headers.
- Fail closed if a secure credential backend is unavailable; do not silently persist secrets in plaintext.

The initial desktop implementation may use Python `keyring` with approved OS-backed providers such as Windows Credential Locker, macOS Keychain and Linux Secret Service/KWallet where available. Backend availability and suitability must be checked before saving credentials.

## 6. Nina product modules outside SPS

Product modules are composed capabilities that may cross several SPS layers:
- `modules/voice_assistant/` — microphone/audio workflow, voice turn orchestration, interruption and playback coordination.
- `modules/conversation/` — channel-independent conversation turn and response handling.
- `modules/session_management/` — conversation/session lifecycle and local history boundary.

Voice input/output providers remain in their respective speech/audio integration packages. Conversation asks the Brain for responses; the Brain uses the Model Gateway.

## 7. Desktop UI and platform decision

**V1 is a desktop application, not a Web UI.**
- Desktop framework: **PySide6**.
- UI technology: **Qt Quick/QML**.
- Audio/device layer: **Qt Multimedia**, wrapped behind Nina-owned audio interfaces.
- Application/backend logic: Python modules, independent of QML.
- Packaging: validate Windows first without coupling core packages to Windows.

The `interfaces/desktop/` package owns presentation only. QML views render application state and emit user intents. Python desktop controllers/view-models connect QML to product module and gateway application services. QML must not call model vendors, handle raw credentials or write application memory directly.

The AI Gateway desktop workspace includes Ollama management, cloud provider connections, masked API-key management, model registry, routing profiles, routing rules/fallback and gateway monitoring. Dedicated screens are planned under `interfaces/desktop/views/ai_gateway/`.

A Web UI is explicitly outside V1 scope. The backend, SPS, Brain, Model Gateway and product modules remain UI-independent.

## 8. Code Knowledge Graph

The repository code graph belongs to L4 Knowledge:
`sps/layers/knowledge/modules/code_knowledge_graph/`.

The first slice implements Python parsing, index assembly and internal import relationships. It reports package-relative paths, definitions, dependencies and parse issues without executing indexed code. The desktop Code Graph now exposes searchable current modules, symbols and incoming/outgoing imports. Persistent snapshots and historical growth remain separate.

Run `python -m nina.sps components` to inspect the L1–L10 hierarchy and `python -m nina.sps code-graph` to export Nina's static Python graph. Neither command uses an API. The graph describes code structure; a separate L5 Experience audit timeline will record why a change was made, its evidence, test outcome, and activation or rollback.

## 9. Dependency direction

- Desktop QML/views -> Python presentation adapters -> product module and gateway application services.
- Product modules -> SPS public runtime/contracts and Brain port contracts.
- Brain -> Model Gateway contracts.
- Model Gateway -> provider adapter contracts and platform abstractions.
- Concrete integrations -> implement ports defined by gateway, Brain or product modules.
- SPS layer modules -> SPS contracts and platform abstractions.
- Composition/bootstrap -> selects concrete implementations and wires dependencies.

Rules:
- No circular imports.
- No SPS layer imports desktop UI.
- No core module imports a concrete provider vendor.
- QML contains presentation behavior only.
- Model Gateway cannot bypass L2 Governance or privacy policy.
- Local-first routing cannot silently fall back to remote providers.
- Concrete integrations are selected at the application composition root.
- Cross-layer orchestration stays in `sps/runtime/`; it is not an eleventh layer.
- Evolution (L8) cannot promote self-modifications without the required governance and verification gates.

## 10. Voice-first delivery sequence

1. PySide6 desktop shell and Qt Quick/QML visual states.
2. Qt Multimedia audio input/output abstractions and device selection.
3. Model Gateway contracts and Ollama/local provider path.
4. Secure API credential storage and cloud provider adapters.
5. Conversation module and replaceable Brain integration.
6. Routing profiles, fallback policy and request tracking.
7. End-to-end voice turn pipeline with interruption handling.
8. Focused tests, Windows packaging and supervisor demo acceptance checks.

The repository scaffold does not imply these capabilities are already implemented.

## 11. Nina thesis prototype boundary

Nina is a desktop voice and text AI assistant. The multiplication case is excluded. The thesis
experiment will start from an unmet real assistant task, demonstrate a new verified capability,
and log the result without a desktop restart. The exact task is not frozen here.

- L4 Knowledge owns source provenance and the read-only code graph. L5 Experience owns the
  evidence timeline. L8 Evolution can propose isolated, versioned skills; L2 Governance and
  L9 Verification must both pass before activation. L10 executes only approved capabilities.
- Read approved sources as untrusted data. Research needs scoped sources, limits, and a stop
  control. Keep research separate from promotion; it cannot modify core, policy, or test gates.
- The desktop now supports loopback Ollama and explicit cloud API routes, optional local speech,
  and read-only Code Graph inspection. Governed skill activation, research runs and experimental
  results are separate milestones.


## 12. Desktop live providers

`application/model_selection.py` is the composition boundary for building requests from the
active settings and cloud codecs. `application/model_transport.py` handles cancelable Qt IO
with transfer deadlines, a response bound, TLS defaults, and no redirects. Neither module
tries a second route after failure. Built-in API keys are sent only to the vendor endpoint;
custom keys are bound to the configured HTTPS endpoint. The user must approve cloud requests
for the active selection. A local key is never needed to reach loopback Ollama.

The controller includes a bounded window of the active conversation and writes a reply to the
conversation that originated the request. It does not send background conversations or files.
Switching the selected model route cancels the pending turn. Offline microphone capture
and SAPI playback are optional speech integrations, not part of the model routing subsystem.
