# Nina development and self-programming contract

Read [README.md](README.md) and [docs/STATUS.md](docs/STATUS.md) before changing
anything. This file is the canonical engineering architecture and development
contract for every human developer, AI coding session and future Nina evolution
controller. The 2026-12-21 research presentation concept in README is locked.
Do not expand scope, claim completion, remove product functionality or change the
research protocol without an explicit owner decision. Work on `main`; no
unnecessary branches, no automatic CI launches. Use manual verification and
regular reviewable commits. Never overwrite unrelated work.

## Architecture and ownership

The ten canonical SPS layers are top-level SPS components; each owns named
modules and nested components under `src/nina/sps/layers/<key>/modules/`.
IDs, names and ordering stay stable; folder keys have no numeric prefixes.
The immutable component manifest in `src/nina/sps/architecture.py` and recursive
manifest contract tests are the source of truth for the actual package tree;
add/remove entries along with real package changes. A placeholder package alone
is not an implementation.

| Layer | Responsibility and module ownership |
|---|---|
| L1 Software DNA | Goals/constraints/contracts, `system_identity`, `invariants`, `capability_model`, `capability_registry`, `module_discovery`; target: authoritative stable capability identity/lifecycle. |
| L2 Governance | `policy_management`, `risk_assessment`, `authorization`, `approval_gates`, `rollback_controls`; authorizes and refuses, never bypasses verification. |
| L3 Cognitive | `intent_interpretation`, `reasoning`, `task_planning`, `brain_integration`; goal/intent, reasoning through external Brain, plan and explain. |
| L4 Knowledge | `project_knowledge`, `context_retrieval`, `snapshot_management`, `validation_knowledge`, `code_knowledge_graph` (parsing/indexing/storage/relationships/queries); single owner of code graph and snapshot/diff retrieval. |
| L5 Experience | `execution_outcomes`, `execution_traces`, `disagreement_records`, `feedback_evidence`; append-only evidence, feedback, execution trace/evolution timeline. |
| L6 Meta-Learning | `capability_evaluation`, `evidence_analysis`, `strategy_selection`, `learning_records`; evaluate fitness/learning strategy from evidence; disagreement is not permission to mutate. |
| L7 Adaptation | `configuration_adaptation`, `environment_adaptation`, `behavior_adjustment`; context/resource strategy shifts without changing executable logic. |
| L8 Evolution | `growth_decision`, `capability_improvement`, `capability_composition`, `capability_creation`, `self_programming`; reuse/adapt/improve/compose/create/defer decision, verified capability evolution/regeneration. |
| L9 Verification & Validation | `validation`, `test_orchestration`, `sandbox_validation`, `evidence_quality`; independent contract/regression/safety gates and sufficient evidence. Manifest display name is Verification. |
| L10 Execution | `action_dispatch`, `execution_adapters`, `file_operations`, `process_control`, `result_delivery`; invoke only approved actions and revisions, expose outcomes. |

Keep cross-layer orchestration in SPS runtime/application services, not an
eleventh layer. The Brain (`brain/`) is replaceable reasoning/model
infrastructure, **outside** L1–L10. Other subsystems (paths relative to `src/nina/`):

- `model_gateway/`: independent provider-neutral contracts, provider/model
  registry, routing engine/profiles, fallback, health, request tracking. Concrete
  integrations implement the contracts in `integrations/ai/providers/`; not
  all scaffolded responsibilities are operational. `config/ai_gateway/` contains
  only nonsecret provider/profile configuration. No vendor SDKs in SPS or Brain.
- `modules/`: cross-layer product capabilities; do not duplicate SPS owners.
- `application/`: Python composition/controllers (desktop chat, model selection,
  bounded Qt transport, planner, studio, workspace, research/semantic retrieval,
  evolution/project evolution). `app.py` wires runtime and desktop.
- `core/`: current assistant state machine, device/provider contracts, settings,
  conversation/history/store, Qt models. `audio/`, `integrations/speech/` own
  device/service adapters. `platform/security/secret_store/` owns secure secrets.
- Native `qml/` and `interfaces/desktop/`: presentation only, QML signals/slots
  only. Keep microphone capture explicit, advanced tools in Nina Core and skill
  changes behind Desktop review. Use shared tokens
  and theme. Current `qml/Nina/CodeGraphScreen.qml` uses read-only Python
  graph controller; extend it, do not duplicate L4. Use existing Qt/QML theme,
  Lumen Ribbons and low-motion preference. The current Canvas ribbon visualization
  is portable; a single ShaderEffect fragment shader is a possible later performance
  optimization, not an implemented feature. No web UI in V1.

Dependency direction: QML -> Python presentation controllers/application services
-> product modules/SPS public contracts/Brain; Brain -> gateway contracts; chosen
integrations implement ports; SPS never imports UI/vendor SDKs. No circular
imports. Keep async, cancellation, bounded response, no redirects and loopback
privacy for local model transport. Remote use requires explicit consent, no
silent cloud fallback. OS-backed secret storage fails closed; no secrets or
private prompts in settings, logs, code, test fixtures or Git.

Names: snake_case files/functions/keys, PascalCase types, UPPER_CASE constants.
Tests named test_*.py. Add unit, contract and integration tests for new
boundaries; use deterministic fakes without credentials. Live Windows/hardware,
Docker and service checks are separate from mock/offscreen tests.
Accepted architecture decisions (formerly ADR-0001–0004) are consolidated here:
modular SPS boundaries, desktop PySide6/QML, Nina-owned gateway, OS-backed secrets.
History is available in Git.

## Research traceability contract

The original synopsis defines these exact requirements; link IDs into event and
experiment evidence (do not change names or invent a pass status).

| ID | Characteristic |
|---|---|
| C01 | Goal-Driven |
| C02 | Governed |
| C03 | Reasoning-Capable |
| C04 | Knowledge-Evolving |
| C05 | Memory-Grounded |
| C06 | Meta-Adaptive |
| C07 | Context-Sensitive |
| C08 | Self-Modifying |
| C09 | Safety-Validated |
| C10 | Action-Grounded |
| C11 | Explainable |
| C12 | Human-Overridable |

| ID | Design principle |
|---|---|
| P01 | Separation of Intent, State, and Logic |
| P02 | Controlled, Governed Evolution |
| P03 | Mandatory Pre-Deployment Verification |
| P04 | Full Observability |
| P05 | Modular, Granular Capabilities |
| P06 | Capability Lifecycle Management |
| P07 | Preservation Before Modification |
| P08 | Knowledge–Logic Separation |
| P09 | Context-Before-Action |
| P10 | Safety Overrides Evolution |

A capability is executable functional logic with stable ID, declared intent,
contract, owner, provenance, independent test evidence and an active revision.
A file/class/component can implement a capability; it is not automatically a
capability. Record origin (baseline or generated), lifecycle (proposed, tested,
approved, active, superseded, retired/rejected/reverted), parent and version.
Count unique active capability IDs, not files/revisions or LLM replies. Capability
differentiation/composition links parent IDs; reuse/adaptation can record events
without adding a capability. Preserve failed attempts rather than rewriting
history. Treat scope and registry data as evidence, not just UI text.

Target pipeline: request/trigger -> scoped goal and context -> observed gap/
fitness/feedback evidence -> reuse/adapt/improve/compose/create/repair/defer
decision -> proposed bounded candidate -> source/policy checks and separate
sandbox tests -> explicit authorized promotion -> active registry and actual
workflow execution -> outcome/experience -> documentation/evidence. Denial,
failure and cancellation preserve stable state. Do not equate retries with
meta-learning; a genuine strategy evaluation requires recorded alternatives and
outcomes.

Target event ledger (schema to implement, not a claim that it exists): immutable
event/run ID, UTC time, prior and resulting capability/revision IDs, originating
request/trigger and goal; why/what/when/how taxonomic classification plus human
explanation; source paths/hashes, graph snapshot IDs, source provenance, decision
alternatives, layer traces, model/route/configuration (redacted), independent test
suite identity and baseline/candidate outcomes; approval/denial/recovery,
activation and observed subsequent reuse; C/P requirement evidence links; outcome
and documentation sync state. Separate planned/simulated data from real runs.
No fabricated events, graph deltas or metrics. Use code-derived snapshots,
append-only durable ledger and read-only UI projections; actual source/test evidence
over narrative summaries.

### Protected evolution boundary

Only generate or replace code in explicitly authorized bounded capability
workspaces. Core system DNA, governance, permission checks, verifier/test harness,
trusted acceptance tests, registry promotion mechanism, logging/lineage,
documentation renderer and this engineering contract are protected from generated
candidate writes. Do not execute unrestricted generated Python on the host.
Require review and independent tests; use isolated execution and a restricted
dispatch contract when activating a generated feature in a running Nina session.
No credentials, network, filesystem or process privileges beyond approved scope;
a Docker test pass alone does not prove runtime isolation. Maintain stable
checkpoints, tamper-resistant evidence, stale-content checks, rollback and recovery.
A generated capability must not approve itself or alter tests to pass. Refuse
unsafe/ambiguous changes. User can cancel, deny, disable, revert; do not bypass
these controls, spawn agents or install dependencies automatically.

Phase 7 (third-party skills/MCP) and Phase 8 (autonomous multi-agent tasks) are
deferred. The bounded internal capability registration/activation required for
the research plan is part of Phase 10, not permission to implement unrestricted
plugins or autonomous execution.

## Mandatory development and documentation lifecycle

1. Reconcile current main/tree and the three documents. Read applicable code and
   tests; record material discrepancies, do not trust stale estimates.
2. Choose the highest priority incomplete scope in STATUS. Preserve the locked
   dashboard and scenario definitions; implement a vertical tested slice with
   correct architecture ownership. Do not add placeholder UI, fake progress or
   synthetic evidence disguised as real data.
3. Run focused tests, relevant contract/integration tests and full suite when
   practical; report exact commands/counts and skip/fail reasons. On real Windows,
   opt in to live verification and record actual device/model/environment.
4. **Update docs as part of the same change.** STATUS is the single living
   development ledger: add/change/remove capability or module entries with
   behavior, owner/source, evidence/test and live-validation status; record
   remaining gaps and next actionable step; append one concise change-log row.
   Update README only for real product behavior/setup or owner-approved scope;
   update this file only for owner-approved architecture/contract changes.
   Mark any unresolved review, test skip, failed experiment or documentation
   mismatch honestly. Do not paste every source file or create extra Markdown.
5. Verify docs match the changed implementation, relative links and actual
   tests; review diff, commit with meaningful message and push to main per owner
   instruction (no automatic CI). When no code has changed, state docs-only.
   Never claim 100% on the basis of a roadmap estimate.

### Nina's own documentation updates (required future capability)

Apply the same lifecycle to Nina-generated **approved** code evolution, not only
external coding agents. A trusted documentation-sync service must derive a
deterministic STATUS delta from the actual source/registry/ledger/test evidence.
Before promotion, stage the exact documentation patch alongside the code and
show it in the review. Only the trusted controller may update authorized
documentation; the generated payload may not write or redefine its own evidence,
policy, acceptance criteria or the locked contract. Keep private runtime traces
and secrets out of repo docs. Publish code, capability registry, snapshots and
status together under an audited revision/transaction with conflict detection,
recovery and rollback; if documentation cannot sync, mark pending/failed and
block claiming completion (preserve or recover prior consistent active state).
Failed/rejected attempts update the local immutable run ledger, never pretend
a capability was added. If the installed app has no authorized writable repo,
save evidence/proposed doc diff locally for explicit review; never silently edit
another checkout or push Git. Only an explicit reviewed publication may push.
Scoped local task capability activation, source/registry snapshots, and a trusted
reviewed STATUS patch are now stored atomically in the ledger. Repository
publication requires a separately authorized reviewed checkout operation. See STATUS
for implementation limits, verification and acceptance.

Keep exactly README.md, AGENTS.md and docs/STATUS.md as canonical maintained
Markdown. Images, test fixtures, licenses and generated local runtime evidence
are not extra maintained documentation. Do not store user data or model weights
in Git.

### Built-in desktop tools (Stages A–D)

Keep conversational intent parsing in L3, single-use reviews in L2 and
approved dispatch in L10. The application owns Qt lifetimes and injects
device and network adapters from integrations. Keep SDKs optional. Preserve
the existing task research registry, experiment baselines and phase boundaries.
Do not execute text returned by tools, files or models. Test expiry, stale
results, exact targets and stop behavior before expanding Pilot. Keep personal
results in the panel. Voice matching cannot authorize an operation.

Windows provisioning belongs in Start-Nina.cmd and scripts/bootstrap_desktop.py.
Keep downloads out of runtime recognizers. Pin model digests, verify before
replacement and preserve valid explicit paths. Keep enrollment user-initiated.

### Stages E–I · supervised assistant

L3 owns the bounded command grammar and proposal validation. L2 owns
single-use reviews and common secret masking. L10 dispatches approved
device operations through adapters. Keep Qt composition in application,
the Windows profile in speech integrations and native services outside SPS.
Treat all planner and tool results as untrusted. Verify each plan step and
recheck permissions at approval. Never infer authorization from a voice match.
Keep usage sampling, login startup and the global shortcut opt-in.
Exercise streamed cancellation, stale callbacks, JSON fallback and the Qt
shell alongside the existing task lifecycle and research fixtures. No Stage J,
plugin installation platform or autonomous execution was added.

### K–N · Browser, personalization and reviewed skills

Keep Playwright objects on one worker in a separate profile. Review each
action and recheck permission, page state and exact targets. Treat mail,
DOM text and model proposals as untrusted. Keep send, power, file changes
and skill activation outside model proposals. Never retry uncertain sends.
Keep skill synthesis in evolution, checks in verification and orchestration
in the SPS runtime. Worktrees belong to the local data repository. Preserve
the trusted operation allowlist, inherited examples, digest checks and
rollback. Keep QML presentation-only and CI manual. Exercise real local
Git worktrees and a controlled Chromium page alongside Qt approval tests.
