# Nina — living development status

Last reconciled: 2026-12-21 against pre-change main `33dcfc5` and R6 implementation.
See [README](../README.md) for the approved product, scenario and dashboard
specification and [AGENTS](../AGENTS.md) for architecture/development rules.
Update this document with every meaningful delivery; inspect source and tests
on current main before trusting a previous status.

**Current state:** desktop assistant with supported local/cloud chat and
supervised project code evolution. Latest code verification: 344 passed, 1 skipped (Windows SAPI), 0 failures (Linux/offscreen).
Historical 96% was a rough estimate of the earlier scoped desktop implementation,
not a measured research completion or production-readiness result. Do not use
that estimate as a claim that the new thesis demonstration is complete.

## Capability and phase inventory

Implemented means code and relevant automated tests are present, not that live
integration or thesis evaluation is complete. Product capability labels here
are an engineering inventory; the scoped active task registry is separate.
Phase IDs are delivery phases, not SPS layer numbers.

| Phase | Current capability and evidence location | Remaining / limitation |
|---|---|---|
| 1 Voice Intelligence | Live-provider desktop text conversation; opt-in Hey Nina, pause detection, bilingual recognizer, optional Piper/SAPI, follow-up and interruption; L2 voice authorization, L3 wake phrase, L10 wake session, `tests/test_bilingual_voice.py`, `test_local_speech_adapters.py`. | Validate real Windows mic, speaker echo, latency and interruption. |
| 2 Memory | Local SQLite conversations/history, notes/preferences, opt-in other-chat user recall/pause/forget; L4 personal memory/recall, `tests/test_conversations.py`, `test_history.py`, `test_research.py`. | Real user acceptance; recall is bounded lexical, not unrestricted learned memory. |
| 3 Vision | Image/crop, screen capture, page-scoped PDF preview/analysis through local Ollama, L4 snapshot_management/vision/documents; `tests/test_workspace.py`, `test_verify.py`. | Live screen and actual installed vision model; no built-in universal OCR. |
| 4 Computer Control | Confirmed app/folder/HTTPS opens; reversible file copy/rename; confirmed Windows pointer/click/navigation/printable typing; L10 action_dispatch/file_operations; `tests/test_workspace.py`, `test_verify.py`. | Real Windows focus/input validation; no unrestricted computer or browser automation. |
| 5 Productivity | Local tasks/reminders/dismiss/snooze, reviewed email draft/ICS export; L3 task_planning/agenda/exchange, `application/planner.py`, `tests/test_planner_developer.py`. | Nine baseline operations; optional approved generated task priority classifies persisted task rows. No live provider sync or closed-app reminders. |
| 6 Developer Assistant | Python diagnostics, test discovery, reviewed single-file patch/undo, Docker unittest runner, GitHub links and user-confirmed gh commit; `application/studio.py`, `tests/test_studio.py`, `test_planner_developer.py`. | Real Docker and signed-in gh validation; no generalized repository automation. |
| 7 Skills & Plugins | Deferred by owner. | Third-party installable skills/MCP not part of current work. |
| 8 Autonomous Agents | Deferred by owner. | Multi-agent/background autonomous execution not part of current work. |
| 9 Knowledge | Local FTS5 and page-addressable PDF, semantic retrieval with installed local embedding model, fresh Python graph and optional Wikipedia; L4 project_knowledge/context_retrieval/code_knowledge_graph, `tests/test_research.py`, `test_code_explorer.py`. | Live model/Wikipedia relevance checks; citations are numbered checks, not guarantee of factual support. |
| 10 Self-Programming | Supervised single/multi-module/nested Python repair/extension; bounded edit scope, same independent tests in fresh Docker baseline/candidate, retries, approval, revision history, checkpoints/recovery/export; L8 self_programming/project/scope, L9 sandbox_validation, L2 rollback_controls/project_journal; `tests/test_evolution.py`, `test_project_evolution.py`. | Live Docker/model checks. Current workflow is disposable external project evolution, not automatic growth of Nina's own runtime registry. Scoped task-gap ledger and restricted internal priority generation, verification, approval, activation/reuse/restart/revert implemented. Repeated importance feedback, verified v2 improvement and controlled isolated repair with version lineage and previous-version restoration implemented; live model pending; local atomic source/registry/graph/STATUS review implemented, repository publication remains separately authorized. |
| Shared: AI gateway | Local Ollama and Colibri loopback; provider-specific or compatible cloud codecs with explicit consent, optional Ollama backup retry; low-memory context/output/model release; `application/model_selection.py`, `model_transport.py`, provider integrations, `tests/test_live_desktop.py`, `test_low_hardware.py`. | Actual target-device model performance, provider compatibility; no automatic cross-provider failover/full health monitor. |

Current desktop Code Graph is interactive and read-only and shows the actual
nested SPS tree, symbols and Python import relationships. Immutable baseline, candidate, activation and rollback source/graph/registry snapshots and deltas are implemented; historical UI and evolution overlays are available in SPS Research. Current supervised
journal has per-revision file/byte deltas and report export, not the complete
research event/experiment ledger; the separate internal task ledger now records real gap, denial and failure decisions. Existing folders do not establish that all
ten layer responsibilities or all C/P criteria are implemented.

## Locked research delivery plan

| Order | Deliverable | Status / acceptance |
|---|---|---|
| R1 | Capability inventory + frozen baseline | **Implemented and automated checks passed.** L1 stable contracts (9 active task IDs), L10 checked dispatch integrated into Planner; L4 baseline store freezes actual Python/QML source, graph, manifest, registry and L9 deterministic acceptance including missing priority. See `tests/test_task_capabilities.py`. Live target capture pending. |
| R2 | Growth decision and trusted event ledger | **Implemented and automated checks passed.** Tools → Tasks → Prioritize tasks calls L10 real dispatch; L2 scope, L6 fitness, L8 alternatives/decision, L5 durable hash-chained run events and L4 baseline link. Denied/failed requests defer with unchanged registry. `tests/test_task_research.py`. |
| R3 | Governed internal capability lifecycle | **Implemented and automated checks passed.** L8 local model prompt, L9 bounded AST interpreter and independent deadline oracle, L2 exact candidate review, atomic L5 source/registry/local STATUS delta; L10 real persisted-task classification, restore/reuse/revert. `tests/test_priority_lifecycle.py` exercises the model path with a deterministic double, not live generation. |
| R4 | Feedback, improvement and regeneration | **Implemented and automated checks passed for locked task case.** L5 distinct hashed task feedback; L6 compares alternatives, L8 improvement/repair prompts; L9 v2 independent importance plus v1 regression, isolated fault witness, scope and stable revision preservation. Real task ordering and previous version restore tested in `tests/test_priority_learning.py`; model double only. |
| R5 | Real historical code graph and documentation sync | **Implemented and automated checks passed for local research transaction.** L4 revision capture/materialization, source/manifest/module/symbol/dependency comparisons, source diff, trusted deterministic STATUS patch with exact review and conflict gate; L5 atomic ledger stores snapshots/source/registry/patch; rollback preview and checkpoint restoration. No automatic repository writes/push; publication remains separate and explicit. `tests/test_research_snapshots.py`. |
| R6 | Research visual workspace | **Implemented and automated checks passed.** Native Evolution Journey, searchable Capabilities, reused interactive Code Graph with before/after statuses and source diff, Experiments & Evaluation with honest empty state; actual event detail, lineage, verification, approval, activation/reuse and contextual C/P evidence. `tests/test_research_dashboard.py`. Measured experiment summaries are R7. |
| R7 | Six repeatable scenarios and evaluation | **Next.** S1–S6 defined in README; fixed fixtures, independent oracle, conventional adaptive comparator, repeated runs, actual counts/rates, stress stability, traceability rubric, compliance evidence; demo export from real ledger. |
| R8 | Target-machine and defense acceptance | Pending. End-to-end live Windows, model, Docker, voice and demo validation; present baseline vs evolved source, active behavior, rejection/recovery and measured limitations. |

Order is a dependency guide, not eight additional product phases. Implement
vertical slices, not empty packages. Stop and record blockers instead of faking
evidence. The primary proof is actual capability creation/activation/reuse and
subsequent improvement/repair; UI alone is not research validity.

### Characteristics and principles: current evidence versus gaps

Exact definitions/IDs are in AGENTS; evidence here reflects current scoped
mechanisms, not final experimental results.

| Requirements | Existing evidence | Still needed |
|---|---|---|
| C01/C03 (goal/reasoning) | Goal-driven supervised proposals; model-assisted context. | Actual gap/fitness decision trace and independent execution. |
| C02/C09/C12, P02/P03/P10 (governance/verification/override) | Explicit approval, independent test comparison, cancel, reviewed rollback. | Guarded internal runtime dispatch/activation tests; actual Docker verification. |
| C04/C05, P08 (knowledge/memory) | Files, code graph, local notes/history, semantic lookup and revision journals. | Evolution decisions demonstrably use validated acquired knowledge/feedback. |
| C06 (meta-adaptive) | Bounded candidate retries and test evidence. | Compare learning strategies and persist evidence-based strategy change; retry alone is insufficient. |
| C07/P09 (context) | Low-memory settings, preferences and scoped retrieval. | S1 prove valid behavior and unchanged source under controlled context. |
| C08, P06 (self-modification/lifecycle) | Supervised external project modification; stored versions. | Own capability creation, activation without restart, reuse, adaptation/differentiation/retirement; actual lifecycle lineage. |
| C10 (action) | Confirmed file actions/tasks/dev tools. | Execute original missing task via genuinely new active capability. |
| C11/P04 (explainable/observability) | Diffs, test outcomes, revision reports. | Complete linked why/what/when/how, telemetry/decision trace and evidence rubric. |
| P01/P05 (separation/modularity) | SPS manifest, modular boundary and nested contract checks. | Demonstrate independent capability contract and changes limited to owning component. |
| P07 (preservation) | Durable snapshots, reviewed recovery and rollback. | Validate denied/failed internal promotion, atomic consistency, docs sync and stable restoration in actual runtime. |

## Verification and acceptance

- R6: `QT_QPA_PLATFORM=offscreen python -m pytest -q`: 344 passed, 1 Windows
  SAPI skip, 0 failures. Actual frozen baseline and candidate/activation ledger
  project into four native QML destinations; read-only catalogue filters,
  graph before/after and source diff are checked. All four screens rendered
  offscreen without QML warnings. No live Windows rendering or experiment data
  claimed.

- R5: `QT_QPA_PLATFORM=offscreen python -m pytest -q`: 342 passed, 1 Windows
  SAPI skip, 0 failures; three new tests verify actual graph/source added and
  removed deltas, candidate versus active state, exact STATUS patch and stale
  document rejection, snapshot digest validation, rollback and registry counts.
  Prior interim test run during source edits correctly rejected stale capture;
  final stable run passed. Snapshots retain actual protected source differences
  from frozen baseline, not guessed graphs. Older event records without
  snapshots retain their source-only evidence; no backfilled historical graph.
  Runtime saves local reviewed patch/state atomically; does not write or push
  to an unauthorized checkout. No repository publication was performed.
- R4: `QT_QPA_PLATFORM=offscreen python -m pytest -q`: 339 passed, 1 Windows
  SAPI skip, 0 failures. Eight new tests verify distinct feedback threshold,
  unmarked/removed task exclusion, actual ordered saved-task results, retained
  deadline policy, version lineage, isolated fault and failed candidate
  preservation, successful replacement, restart/rollback, and model prompt
  privacy with a deterministic double. An earlier concurrent run rejected
  a baseline capture while source was being edited (intended stale-source gate);
  rerun on stable source passed. Live S3/S4 experiments remain unmeasured.
- R3: `QT_QPA_PLATFORM=offscreen python -m pytest -q`: 331 passed, 1 Windows
  SAPI skip, 0 failures; 16 added tests include prohibited source, failed and
  cancelled proposal, stale approval, corruption, actual task execution, same
  dispatcher activation, restart/reuse and revert. Independent acceptance uses
  a bounded pure-expression interpreter (no imports, exec/eval, calls, attributes,
  filesystem/network/process access); source and trusted oracle/interpreter hash
  are rechecked before approval and on restore. No Docker or live model invocation
  was performed for this lane. Qt transport is tested with a deterministic double.
  Candidate source is a logical module stored in the ledger, not an imported
  executable file. The local deterministic STATUS delta is reviewed and
  recorded atomically; repository publication and graph revision diffs are R5.
- R2: `QT_QPA_PLATFORM=offscreen python -m pytest -q`: 315 passed, 1 Windows
  SAPI skip, 0 failures; five new tests cover real gap, denial, failure, hash
  chain integrity/reopen and desktop request. The local ledger is not an
  externally signed audit store; an OS owner with full database privileges
  remains outside its trust boundary. No real S2–S4 result claimed.
- R1: `QT_QPA_PLATFORM=offscreen python -m pytest -q`: 310 passed, 1 Windows SAPI
  skip; six new focused tests pass. `python -m nina.sps freeze-baseline /tmp/nina-r1-final`
  recorded 266 Python/QML source files, 226 graph modules, 9 active capabilities
  and 10 passing acceptance checks, including absent priority and restart
  persistence; snapshot ID `6487634058a3c82504842240fccfd5e40abd74a4260d3cfa3f443af411cfe83d`.
  This is a local disposable baseline capture, not a live S2–S4 experiment.
  SQLite immutability and digest detect ordinary corruption, not an owner with
  arbitrary local database privileges. Baseline uses no model.
- Research delivery count: **6/8 (75%)** R milestones implemented and
  automated-verified; this is an unweighted count, not thesis validity or
  production readiness. Windows/live verification remains pending.


- Prior verified source: `9972939`; full suite `QT_QPA_PLATFORM=offscreen python -m pytest -q`:
  304 passed, 1 Windows SAPI skip, 0 failures (Linux/offscreen, mostly deterministic
  doubles; pytest dependency deprecation warning). Does not validate target
  integrations. Documentation-only change verification is logged below.
- `python -m nina.sps components` and `python -m nina.sps code-graph` export the
  actual structure read-only; nested manifest contract checks both directions.
- Live Windows acceptance: run `python -m nina.verify --live --project --embedding-model embeddinggemma`
  after installing configured local model/Docker/gh; separately `--voice`. Check
  mouse and keyboard manually against a disposable window. Verify live model
  response and semantic relevance, screen/vision, GitHub and rollback individually.
- On target limited hardware, compare low memory off/on on same installed model:
  peak working set (Nina **and** engine), available RAM, disk activity, model
  settings, cold/warm latency, output truncation. Repeat voice cases: silence,
  no wake, valid request, mute, focus loss, cancellation, interruption, echo.
- Thesis evaluation: no measured S1–S6 comparison results yet. Store test
  fixture/run IDs, versions, inputs/contracts, metrics, and evidence in the local
  research ledger, not invented screenshots or committed private logs.

## Maintenance log

Keep newest entries first. Record actual changes, verification and blockers.
Link source commits/test IDs or use pre-change revision plus named check; avoid
self-referential commit-hash claims. Preserve Git history for full diffs.

| Date | Change | Verification / next |
|---|---|---|
| 2026-12-21 | R6: native read-only evolution timeline, capability catalogue, actual historical graph/source comparison and experiment destination. | 344 passed, 1 Windows-only skip; R7 next. |
| 2026-12-21 | R5: actual revision source/graph/registry snapshots, computed component/symbol/import diffs and exact reviewed STATUS patch transaction; rollback review. | 342 passed, 1 Windows-only skip; R6 next. |
| 2026-12-21 | R4: feedback-derived strategy selection, importance contract extension with regression, isolated fault/repair, version lineage and rollback. | 339 passed, 1 Windows-only skip; R5 next. |
| 2026-12-21 | R3: bounded local generation, independent restricted-source oracle, exact review, atomic local activation/reuse/restart and revert. | 331 passed, 1 Windows-only skip; live model and R4 pending. |
| 2026-12-21 | R2: real priority request, scope denial, evidence-based growth decision, durable linked hash chain and task UI entry. | 315 passed, 1 Windows-only skip; R3 next. |
| 2026-12-21 | R1: L1 task contracts/registry, L10 real task dispatch, L4 immutable baseline snapshot and L9 fixture oracle. | 310 passed, 1 Windows-only skip; explicit baseline freeze passed, R2 next. |
| 2026-12-21 | Locked growth-centric research presentation and scenarios; consolidated product/setup, architecture/agent contract and living status into three docs; defined trusted Nina docs-sync requirement. | Docs/comment-only; link/ID checks, JSON component and graph exports, compileall and diff checks pass. Full pytest not rerun: pytest unavailable in this environment. R1 next. |
| 2026-12-20 | `9972939`: optional local hybrid semantic retrieval, validated model inventory, bounded cache, citation dedup, readiness flag. | 304 passed, 1 Windows-only skip; live model pending. |
| 2026-12-20 | `e1d486a`: nested packages/src layouts, scoped edits/new modules, immutable tests, persisted journal/revision export and recovery. | 294 passed, 1 Windows-only skip; live Docker/model pending. |

**Handoff:** R7 next: implement S1–S6 paired scenario runner, measured evaluation
and local evidence export; distinguish fixture/model-double evidence from live
model experiments. Keep Phase 7/8 deferred.
