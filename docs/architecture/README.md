# Nina Architecture

## 1. Top-level ownership

| Area | Owns | Must not own |
|---|---|---|
| `sps/` | Canonical ten layers, contracts and SPS runtime | Desktop UI, concrete AI vendors, audio-device implementations |
| `brain/` | Replaceable reasoning/model boundary | SPS layer identity or product UI |
| `modules/` | User-facing product capabilities such as voice and conversation | Duplicated SPS policy, registry or verification logic |
| `interfaces/desktop/` | PySide6 + Qt Quick/QML windows, views, widgets, themes and assets | Conversation reasoning or provider orchestration |
| `integrations/` | Concrete AI/STT/TTS/audio/OS adapters | Product workflow decisions |
| `platform/` | Configuration, event bus, logging, persistence, DI, diagnostics and security primitives | Domain-specific assistant behavior |
| `tests/` | Unit, contract, integration and acceptance verification | Runtime product behavior |
| `docs/` | Architecture decisions, development guidance and module ownership | Runtime configuration or private user data |

## 2. Layer hierarchy

The ten SPS layers are themselves the top-level SPS modules. Each layer has its own `modules/` directory; complex modules may contain further submodules and components.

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

The authoritative code manifest is `src/nina/sps/architecture.py`. Per-layer `README.md` files define ownership and planned module boundaries.

Layer folders use their canonical names without numeric prefixes:
- `sps/layers/software_dna/`
- `sps/layers/governance/`
- `sps/layers/cognitive/`
- `sps/layers/knowledge/`
- `sps/layers/experience/`
- `sps/layers/meta_learning/`
- `sps/layers/adaptation/`
- `sps/layers/evolution/`
- `sps/layers/verification/`
- `sps/layers/execution/`

Layer ordering and stable IDs remain L1-L10 in `src/nina/sps/architecture.py`; folder names do not duplicate that numbering.

## 3. Brain boundary

The Brain is a replaceable reasoning subsystem at `src/nina/brain/`, deliberately outside the ten-layer count. L3 integrates with the Brain through an explicit port/contract. Concrete model clients belong under `src/nina/integrations/ai/`; switching model providers must not change the SPS layer structure.

## 4. Product modules outside SPS

Product modules are composed capabilities that may cross several SPS layers. They are not forced into one layer.

Initial modules:
- `modules/voice_assistant/` — microphone/audio workflow, voice turn orchestration, interruption and playback coordination.
- `modules/conversation/` — channel-independent conversation turn and response handling.
- `modules/session_management/` — conversation/session lifecycle and local history boundary.

The voice assistant uses Speech-to-Text and Text-to-Speech adapters from `integrations/`, the Brain boundary for response generation, and the SPS runtime for governed conversation processing.

## 5. Desktop UI and platform decision

**V1 is a desktop application, not a Web UI.**

- Desktop framework: **PySide6**.
- UI technology: **Qt Quick/QML**, chosen for fluid animation, custom visual components and a polished voice-first experience.
- Audio/device layer: **Qt Multimedia**, wrapped behind Nina-owned audio interfaces.
- Application/backend logic: Python modules, independent of QML.
- Packaging: keep the app structure suitable for desktop distribution; validate Windows first during local development, without coupling SPS or business logic to Windows.

The `interfaces/desktop/` package owns presentation only. QML views render application state and emit user intents. Python desktop controllers/view-models connect QML to product module application services. QML must not call model vendors, write application memory directly, or bypass voice/conversation services.

The initial desktop voice console includes listening, thinking, speaking, muted, error and disconnected states; transcript; microphone/device controls; stop/interrupt; and settings.

A Web UI is explicitly outside V1 scope. The backend, SPS framework, Brain and product modules remain UI-independent so a web client can be introduced later as a separate interface without rewriting core functionality.

## 6. Code Knowledge Graph

The repository code graph belongs to L4 Knowledge:
`sps/layers/knowledge/modules/code_knowledge_graph/`.

Its planned submodules are parsing, indexing, storage, relationships and queries. It indexes source metadata and symbols; indexed source files are not executed. Keep graph policy and knowledge semantics in L4, with generic persistence mechanics delegated to platform ports.

## 7. Dependency direction

- Desktop QML/views -> Python desktop presentation adapters -> product module application services.
- Product modules -> SPS public runtime/contracts and Brain port contracts.
- SPS layer modules -> SPS contracts and platform abstractions.
- Concrete integrations -> implement ports defined by SPS, Brain or product modules.
- Composition/bootstrap -> selects concrete implementations and wires dependencies.

Rules:
- No circular imports.
- No SPS layer imports desktop UI.
- No core module imports a concrete provider vendor.
- QML contains presentation behavior only; business workflows live in Python application modules.
- Concrete integrations are selected at the application composition root.
- Cross-layer orchestration stays in `sps/runtime/`; it is not an eleventh layer.
- Governance (L2) decides permission; Execution (L10) performs only authorized work.
- Verification (L9) validates; Experience (L5) records outcomes and evidence.
- Evolution (L8) cannot promote self-modifications without the required governance and verification gates.

## 8. Voice-first delivery sequence

1. PySide6 desktop shell and Qt Quick/QML visual states.
2. Qt Multimedia audio input/output abstractions and device selection.
3. Speech-to-Text and Text-to-Speech provider adapters.
4. Conversation module and replaceable Brain integration.
5. End-to-end voice turn pipeline with interruption handling.
6. SPS contracts/runtime integration and focused automated tests.
7. Windows desktop packaging and supervisor demo acceptance checks.

The repository scaffold does not imply these capabilities are already implemented.
