# Nina delivery phases

Delivery phases span the ten existing SPS layers. The layers remain the root components.
Each layer owns modules, which own nested packages. The desktop calls these through
application services. External engines and credentials stay in adapters. A roadmap entry
does not authorize a tool call or enable a capability.

Run `python -m nina.sps components` for the recursive implementation tree. The test
`test_nested_manifest` checks both directions against packages on disk. Register new
branches in `sps/architecture.py` as they ship. Only implemented packages belong in the
tree. Keep the phase order below when extending the desktop.

| Phase | Main component owners | Delivery and acceptance criteria |
|---|---|---|
| 1 Voice Intelligence | L2 authorization, L3 intent_interpretation, L10 execution_adapters | Opt-in wake, pause detection, bilingual input, optional Piper playback, follow-up and interruption work with synthetic samples. Real microphone, speaker echo and cold-start latency still need target-device validation. |
| 2 Memory | L4 context_retrieval, L5 feedback_evidence, L2 policy_management | Implemented saved chats, preferences, local note recall, opt-in cross-conversation user-message recall, pause and per-note removal. Explicit notes persist until removed. Restart and forgetting tested. |
| 3 Vision | L4 snapshot_management, L3 reasoning, L2 approval_gates | Image and primary-screen cropping, text and page-scoped PDF previews, and Ollama analysis implemented. Verify capture and inference on the target PC. |
| 4 Computer Control | L10 process_control, file_operations and execution_adapters, L2 authorization | Tools supports confirmed Calculator, Notepad, folder and HTTPS opens. Adds confirmed Windows clicks, pointer moves, navigation keys, reviewed Unicode typing and reversible file copy or rename. Pending Windows validation. |
| 5 Productivity | L3 task_planning, L10 action_dispatch, L5 execution_outcomes | Editable local tasks, reminders and ten-minute snoozes persist across restarts. Email opens a reviewed draft. Calendar exports reviewed local-time ICS events with stable UIDs. Confirmation is single-use. Live provider sync is outside this desktop workflow. |
| 6 Developer Assistant | L4 code_knowledge_graph, L9 test_orchestration, L10 file_operations | Python diagnostics, test discovery and GitHub navigation implemented. Single-file patch review and undo, Docker unittest runner and confirmed gh commits implemented. Docker and signed-in gh require target-machine checks. |
| 7 Skills & Plugins | L1 capability_registry and module_discovery, L2 risk_assessment | Deferred. Install, inspect, revoke and remove skills and MCP connectors. Enforce permissions before invoking external services. |
| 8 Autonomous Agents | L3 task_planning, L5 execution_traces, L10 action_dispatch | Deferred. Delegate bounded background tasks with independent scopes, visible progress, cancellation and recovery. |
| 9 Knowledge System | L4 project_knowledge, code_knowledge_graph and context_retrieval | Combined local FTS5 passages including page-addressable PDFs, optional bounded local Ollama semantic search (session cache, installed model check, keyword fallback), fresh code graph and opt-in English Wikipedia extracts with deduplicated citations. Live model/endpoint and relevance checks remain. |
| 10 Self-Programming | L6 evidence_analysis, L7 behavior_adjustment, L8 self_programming, L9 sandbox_validation, L2 rollback_controls | Evolution compares the original and generated candidates on a separate suite, retries up to three attempts and requires confirmed promotion. Content-checked rollback persists. Project evolution additionally supports nested packages and src/test layouts, bounded edit scopes over complete Python snapshots, new modules, reviewed interrupted-revision recovery and exportable evolution history. Live Docker and model validation pending. |

## Current nested components

- Governance → authorization → voice controls eligibility for wake listening.
- Cognitive → intent_interpretation → voice → wake_phrase parses the beginning of a transcript.
- Knowledge → context_retrieval → personal_memory → recall ranks matching notes.
- Knowledge → project_knowledge → semantic validates and ranks bounded embedding batches.
- Adaptation → configuration_adaptation → inference → low_memory trims complete earlier turns.
- Execution → execution_adapters → voice → wake_session coordinates the local recognizer.
- Evolution → self_programming → cycle checks existing Python definitions, including
  decorators, return annotations and class bases, before testing an extension or repair.
- Verification → sandbox_validation → comparison runs the original and proposed code
  against the same trusted unittest file and compares test IDs and outcomes.
- Governance → rollback_controls → checkpoints retains confirmed versions for sequential undo.

- Evolution → self_programming → project validates multi-module changes and immutable tests.
- Evolution → self_programming → project → scope bounds model context and editable modules.
- Verification → sandbox_validation → project compares imported modules in isolated containers.
- Governance → rollback_controls → project_journal persists project revisions and reviewed recovery.

## Device acceptance

After desktop setup use `python -m nina.verify` in Nina's environment. Add `--live`
to exercise the disposable repair, local model and external reads. Add `--voice`
to enable the microphone check. See the README for dependencies and data flows.
Record each result separately. A successful sample still requires real device checks.


On Windows, run a short prompt twice against the same installed local model with low memory
off and on. Record peak working set, available RAM, disk activity, cold and warm response time,
and whether the response was cut short. Check the actual server process as well as Nina.
For voice, test silence, a phrase without the wake word, a complete wake command, mute,
switching models, losing focus, Esc and interrupt during playback. Verify the local chat
history contains only intended requests. Repeat with a small Whisper model on CPU.
