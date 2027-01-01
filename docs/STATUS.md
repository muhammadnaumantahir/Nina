# Nina — living development status

Last reconciled 2027-01-01 against pre-change main `4fa96b4` for navigation cleanup.
See [README](../README.md) for the approved product, scenario and dashboard
specification and [AGENTS](../AGENTS.md) for architecture/development rules.
Update this document with every meaningful delivery; inspect source and tests
on current main before trusting a previous status.

**Current state:** desktop assistant with supported local/cloud chat and
supervised project code evolution. See the Stages K–N entry below for the latest subset verification and Windows limitations.
Historical 96% was a rough estimate of the earlier scoped desktop implementation,
not a measured research completion or production-readiness result. Do not use
that estimate as a claim that the new thesis demonstration is complete.

Desktop chat answers basic identity and creator questions from SPS Software DNA
before any model routing. Windows uses its native window frame so maximize
follows the monitor's work area. Settings also shows the canonical Software DNA
components and memory types with the storage and use of each type.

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

Gemini Auto routing uses Google model discovery, bounded same-provider fallback
and an in-memory model cooldown through the desktop gateway. Settings preserves
manual model pinning and explicit cloud consent. Regression coverage is in
`tests/test_gemini_auto.py`; live Gemini authentication was not exercised.

Current desktop Code Graph is interactive and read-only and shows the actual
nested SPS tree, symbols and Python import relationships. Immutable baseline, candidate, activation and rollback source/graph/registry snapshots and deltas are implemented; historical UI and evolution overlays are available in SPS Research. The external project journal retains per-revision file/byte deltas and report export; the separate internal task ledger records gap, denial, lifecycle decisions and paired experiment results with linked trial evidence. Existing folders do not establish that all
ten layer responsibilities or all C/P criteria are implemented.

## Locked research delivery plan

| Order | Deliverable | Status / acceptance |
|---|---|---|
| R1 | Capability inventory + frozen baseline | **Implemented and automated checks passed.** L1 stable contracts (9 active task IDs), L10 checked dispatch integrated into Planner; L4 baseline store freezes actual Python/QML source, graph, manifest, registry and L9 deterministic acceptance including missing priority. See `tests/test_task_capabilities.py`. Live target capture pending. |
| R2 | Growth decision and trusted event ledger | **Implemented and automated checks passed.** Tools → Tasks → Prioritize tasks calls L10 real dispatch; L2 scope, L6 fitness, L8 alternatives/decision, L5 durable hash-chained run events and L4 baseline link. Denied/failed requests defer with unchanged registry. `tests/test_task_research.py`. |
| R3 | Governed internal capability lifecycle | **Implemented and automated checks passed.** L8 local model prompt, L9 bounded AST interpreter and independent deadline oracle, L2 exact candidate review, atomic L5 source/registry/local STATUS delta; L10 real persisted-task classification, restore/reuse/revert. `tests/test_priority_lifecycle.py` exercises the model path with a deterministic double, not live generation. |
| R4 | Feedback, improvement and regeneration | **Implemented and automated checks passed for locked task case.** L5 distinct hashed task feedback; L6 compares alternatives, L8 improvement/repair prompts; L9 v2 independent importance plus v1 regression, isolated fault witness, scope and stable revision preservation. Real task ordering and previous version restore tested in `tests/test_priority_learning.py`; model double only. |
| R5 | Real historical code graph and documentation sync | **Implemented and automated checks passed for local research transaction.** L4 revision capture/materialization, source/manifest/module/symbol/dependency comparisons, source diff, trusted deterministic STATUS patch with exact review and conflict gate; L5 atomic ledger stores snapshots/source/registry/patch; rollback preview and checkpoint restoration. No automatic repository writes/push; publication remains separate and explicit. `tests/test_research_snapshots.py`. |
| R6 | Research visual workspace | **Implemented and automated checks passed.** Native Evolution Journey, searchable Capabilities, reused interactive Code Graph with before/after statuses and source diff, Experiments & Evaluation with honest empty state; actual event detail, lineage, verification, approval, activation/reuse and contextual C/P evidence. `tests/test_research_dashboard.py`. Measured experiment summaries are implemented in R7. |
| R7 | Six repeatable scenarios and evaluation | **Implemented and automated checks passed for fixture-mode trials.** Real S1 read batching and unchanged outputs/source, isolated S2–S6 task lifecycle, fixed-rule counterpart, independent scenario oracles, paired repetition, measured counts/rates, repeated triggers, scoped P01–P10 criteria and four-part traceability rubric, linked evidence/graph and verifiable JSON export. Explicit live Ollama trial route with interactive review; live measurement pending. `tests/test_research_experiments.py`. |
| R8 | Target-machine and defense acceptance | **Blocked on target-machine access.** Linux/offscreen check and real fixture demo/export completed; Windows SAPI/window input, local model, Docker, voice I/O, performance and actual live-model S2–S4 remain unverified. Run target checklist below. |

Order is a dependency guide, not eight additional product phases. Implement
vertical slices, not empty packages. Stop and record blockers instead of faking
evidence. The primary proof is actual capability creation/activation/reuse and
subsequent improvement/repair; UI alone is not research validity.

### Characteristics and principles: current evidence versus gaps

Exact definitions/IDs are in AGENTS; evidence here reflects current scoped
mechanisms, not final experimental results.

| Requirements | Existing evidence | Still needed |
|---|---|---|
| C01/C03 (goal/reasoning) | Scoped priority gap, fitness and independent decision traces; model prompt. | Live-model acceptance. |
| C02/C09/C12, P02/P03/P10 (governance/verification/override) | Exact candidate review/hash and independent verifier, cancellation, protected request denial, rollback; fixture checks. | Actual target Docker/model verification. |
| C04/C05, P08 (knowledge/memory) | Immutable graph, local notes/history, semantic lookup, distinct persisted importance feedback and evaluated improvement. | Live relevance and wider knowledge-dependent evolution. |
| C06 (meta-adaptive) | Actual distinct feedback pressure; compare reuse/adapt/improve/defer; v2 enhancement and repeated reuse. | Live model and broader strategy selection. |
| C07/P09 (context) | Low-memory SQLite read batching, S1 actual policy change, valid result and unchanged source. | Measure target working set and latency, not inferred from batching. |
| C08, P06 (self-modification/lifecycle) | Bounded internal source creation, improvement, isolated repair, activation, reuse, rollback and lineage demonstrated with fixture candidates. | Live generated module acceptance; not unrestricted evolution. |
| C10 (action) | Actual persisted task priority dispatch through new approved restricted module; verified reuse and restart. | Live-model candidate on target. |
| C11/P04 (explainable/observability) | Four-destination dashboard, linked decisions and lifecycle source/graph diffs; measured traceability rubric. | Live defense walkthrough. |
| P01/P05 (separation/modularity) | Manifest, independent contract, scoped activation changes only the owned generated logical module; trial oracle checks persisted state. | Wider domain validation. |
| P07 (preservation) | Hash-chain, atomically reviewed local STATUS/snapshot/registry/source, failed candidate preservation and prior registry/behavior restoration. | Target recovery and authorized repository publication. |

## Verification and acceptance

- R7: `QT_QPA_PLATFORM=offscreen python -m pytest -q`: 350 passed, 1 Windows
  SAPI skip, 0 failures. Six new tests verify paired repeated real task-domain
  fixture execution, independent acceptance, rates, actual read batching,
  evidence/path/hash checks, read-only dashboard/linked graph, explicit live
  approval boundary and local Ollama request shape (transport double). Populated
  evaluation and journey screens rendered offscreen without QML warnings.
  `python -m nina.sps run-experiments <local-research-folder> --repeats 3 --fixture-model`
  run `2529f5b5a00548a7a8c7cbf42687d8f7`: 36 actual scenario outcomes,
  fixed-rule counterpart 6/18 (S1/S5 only) and SPS fixture workflow 18/18
  (all S1–S6, three repetitions). SPS failures 3/12 candidates, all deliberate
  S6 injections; non-injected failures 0/9; rollback 3/3; valid reuse 18/18.
  Four-part local trace rubric 72/72 each mode; all scoped SPS principle
  criteria met (not general P01–P10 proof). Mean per-scenario wall time:
  fixed-rule 76.96 ms, fixture SPS 1411.09 ms; not live model latency. An
  earlier trial exposed a tuple/list comparison mismatch on S6 (restored
  behavior and revision were correct); canonical JSON comparison fixed it,
  and final rerun passed. Full export verified 36 results, six immutable
  baseline snapshots and 150 linked events. Evidence remains local; no private
  trial data or fabricated live results committed. Live Ollama S2–S4 pending.
- R8 readiness: `QT_QPA_PLATFORM=offscreen python -m nina.verify` returned 1:
  GitHub CLI present; Whisper files, Windows SAPI/window discovery, Docker CLI
  and configured local model not ready. Headless Linux has no usable microphone
  or speaker, no Docker/Ollama. Default graphical launch needs a display;
  offscreen verification used here. Actual target Windows, live hardware,
  local model and defense acceptance still blocked. Static component export:
  10 layers; graph 239 modules, zero index issues.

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
- Research delivery count: **7/8 (87.5%)** R milestones implemented and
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
- Thesis evaluation: fixture-mode S1–S6 paired comparison recorded above; no live S2–S4 results yet. Store test
  fixture/run IDs, versions, inputs/contracts, metrics, and evidence in the local
  research ledger, not invented screenshots or committed private logs.

## Maintenance log

Keep newest entries first. Record actual changes, verification and blockers.
Link source commits/test IDs or use pre-change revision plus named check; avoid
self-referential commit-hash claims. Preserve Git history for full diffs.

| Date | Change | Verification / next |
|---|---|---|
| 2026-12-29 | Gemini model discovery, Auto text chat routing and bounded same-provider fallback. | Mocked transport regression coverage; live provider validation pending. |
| 2026-12-21 | R7: paired S1–S6 runner and actual fixture measurements, bounded context policy, verified trial export and dashboard evaluation; local Ollama interactive live route. | 350 passed, 1 Windows-only skip; final three-repeat fixture SPS 18/18 vs fixed-rule 6/18. R8 target acceptance blocked. |
| 2026-12-21 | R6: native read-only evolution timeline, capability catalogue, actual historical graph/source comparison and experiment destination. | 344 passed, 1 Windows-only skip; R7 next. |
| 2026-12-21 | R5: actual revision source/graph/registry snapshots, computed component/symbol/import diffs and exact reviewed STATUS patch transaction; rollback review. | 342 passed, 1 Windows-only skip; R6 next. |
| 2026-12-21 | R4: feedback-derived strategy selection, importance contract extension with regression, isolated fault/repair, version lineage and rollback. | 339 passed, 1 Windows-only skip; R5 next. |
| 2026-12-21 | R3: bounded local generation, independent restricted-source oracle, exact review, atomic local activation/reuse/restart and revert. | 331 passed, 1 Windows-only skip; live model and R4 pending. |
| 2026-12-21 | R2: real priority request, scope denial, evidence-based growth decision, durable linked hash chain and task UI entry. | 315 passed, 1 Windows-only skip; R3 next. |
| 2026-12-21 | R1: L1 task contracts/registry, L10 real task dispatch, L4 immutable baseline snapshot and L9 fixture oracle. | 310 passed, 1 Windows-only skip; explicit baseline freeze passed, R2 next. |
| 2026-12-21 | Locked growth-centric research presentation and scenarios; consolidated product/setup, architecture/agent contract and living status into three docs; defined trusted Nina docs-sync requirement. | Docs/comment-only; link/ID checks, JSON component and graph exports, compileall and diff checks pass. Full pytest not rerun: pytest unavailable in this environment. R1 next. |
| 2026-12-20 | `9972939`: optional local hybrid semantic retrieval, validated model inventory, bounded cache, citation dedup, readiness flag. | 304 passed, 1 Windows-only skip; live model pending. |
| 2026-12-20 | `e1d486a`: nested packages/src layouts, scoped edits/new modules, immutable tests, persisted journal/revision export and recovery. | 294 passed, 1 Windows-only skip; live Docker/model pending. |

**Handoff:** R8 target acceptance is the remaining research milestone. On the
real Windows target install/configure Ollama and Docker, run the documented
interactive live paired trials and `nina.verify` live/project/voice checks,
confirm physical I/O and UI walkthrough, capture timing/working-set measurements
and export actual defense evidence; record failures/limitations and resulting
acceptance without claiming results from fixture tests. Keep product Phases 7
and 8 deferred.

Nina Auto is an opt-in direct cloud chat route. It discovers Gemini chat models,
uses configured providers' own stored keys, and retries other supported routes
with a bounded per-request budget and cooldowns.

2026-12-29 Models & API: added a Keys / Chat models view (`core/model_hub.py`, `qml/Nina/ModelHubPanel.qml`)
with add, key-file import, custom endpoint, explicit plaintext export and routing strategies used by Nina Auto.
Catalog `config/ai_gateway/chat_catalog.json` is a snapshot derived from FreeLLMAPI and OmniRoute (both MIT).
Evidence: `tests/test_model_hub.py`, full offscreen suite. Not verified: live provider calls and Windows UI.
Limits: one key per provider; reliability scores are per session.

### 2026-12-29 · Nina Core and Model Hub integration

- The Software DNA identity and memory catalog are visible in General. Nina Core
  uses the L4 personal memory store for typed facts, local recall, provenance,
  expiration and relationship browsing. Working facts use a temporary table.
  Review flags cover repeated facts and entries at least 90 days old.
- The desktop controller records approved style revisions, per-task Nina Auto
  routing results and per-revision task outcomes. The Brain page uses local
  ratings and measured latency. The Skills and Evolution pages use the active
  dispatcher, task planner and research ledger. Existing verification,
  approval and rollback paths remain in charge of executable changes.
- Merged Model Hub at 1bc257a. Explicit model orders take precedence and an
  empty enabled set stops routing. The current FreeLLMAPI test route delegates
  upstream selection to that service and does not populate Nina Auto statistics.
- Verification on Windows with Qt offscreen included 116 focused application,
  lifecycle and evolution tests and 98 settings, architecture and gateway
  tests. The final review-filter and interface pass reran 51 overlapping
  tests including tests/test_nina_core.py. The Windows app launched successfully.
  Candidate-generation tests use fixtures. No live generated revision was activated.
- Simple English and Roman Urdu patterns can draft a fact for explicit review.
  Repeated routing failures show advice that clears on recovery. A live desktop
  chat test through the configured loopback route returned the expected text.
- Remaining work includes unrestricted natural-language extraction, multi-step
  strategy proposals and broader skill families beyond the registered task
  operations. Only response style has user-editable DNA revision history.
- Final merged verification ran 150 tests across Nina Core, Model Hub, chat, settings, Qt, task research and SPS contracts. All passed.

### 2026-12-30 · Desktop redesign (owner's mockup)

- Sidebar, chat, All chats and a full-window Nina Core walkthrough (Evolution,
  Capabilities, Code Graph) now follow the owner's five-screen mockup. The mockup's
  sample content is not used; screens show stored chats and ledger evidence only.
- Saved chats and History merged into All chats; rename/delete moved to the chat
  title. Tools, Memory and brain, and Research evidence moved under Settings. The
  home orb, status chips and keyboard-hints toggle were removed.
- New chat attachment for one PDF or text file (`application/attachment.py`).
- `application/story.py` derives the day-by-day and capability views.
- Verification: 370 passed, 1 skipped (Windows SAPI), Linux/offscreen. Windows,
  live models and real audio were not tested. `docs/screenshots` still shows the
  previous design.
- Known gap: the mockup's in-chat offer to build a missing skill is not implemented;
  priority generation still starts from Tools → Tasks.

### 2026-12-30 · Design fidelity pass (mockup PDF)

- Matched the five mockup screens more closely: sidebar, page margins, composer,
  All chats spacing, walkthrough tabs and type scale, Code Graph rows.
- Rename, Delete and Copy now appear on hover or keyboard focus. Send is no longer
  dimmed when empty. "All files" and "Refresh index" are header links.
- Verification: 370 passed, 1 skipped (Windows SAPI); screenshots compared on
  Linux/offscreen with seeded sample data. Windows rendering was not checked.

### 2026-12-31 · Built-in desktop tools, Stages A–D

- A. Shared typed and spoken command parser in L3, expiring single-use L2
  reviews and L10 adapter dispatch. Optional Windows media and brightness,
  local health, clipboard preview, filename search and allowlisted opens.
  Exact English and Roman Urdu commands only. No general model planning.
- B. Session-only speaker matching before local transcription, timed open-palm
  interruption, approved webcam and screen questions via local Workspace
  vision, plus a floating Qt panel. Requires compatible local models.
- C. Explicit DDGS search/news, Open-Meteo, local agenda brief, Windows
  reminder notifications while running, separate Google desktop OAuth
  for unread subjects, drafts, primary calendar listing and event creation.
  No mail sending, background sync or notifications after exit.
- D. Supervised one-step Windows UI Automation with exact target selection,
  accessible browser text and tabs, window state changes, pointer movement,
  cancellation and outcome checks. Generic invokes report unverified effects.
  No OpenUltron dependency. Research capabilities and phases 7–8 unchanged.
- Verification on Linux/offscreen with files fetched via GitHub. Main selected
  run 215 passed and Windows SAPI skipped. Additional 54 evolution, project,
  verification and experiment cases passed including two reruns after fetching
  missing source and examples. 269 distinct passes across these runs. This
  is a subset of the repository suite. Ruff passed on new Python modules
  and tests. The environment emitted a pytest plugin deprecation warning.
- Pending target acceptance includes Windows UIA, mouse takeover, display and
  media keys, notifications, live Google consent, DDGS/weather, real voice
  enrollment and false matches, camera gestures and local vision latency.
  Google and weather checks used doubles. See README for setup and limits.

### 2026-12-31 · Windows launcher setup

- Start-Nina.cmd and scripts/bootstrap_desktop.py provision Python, VC++
  when missing, the desktop/AI/everyday extras and four digest-checked local
  assets. Valid user overrides are retained. No automatic enrollment or camera use.
- Linux verification covered 79 passing focused tests, one Windows SAPI skip,
  archive extraction and offline reuse. Real model smoke checks produced a
  512-value speaker embedding on synthetic audio and no gestures on a blank image.
  Windows installer, CMD execution, device accuracy and live enrollment remain
  unverified.

### 2026-12-31 · Stages E–I built-in desktop expansion

- E. L3 assistant_plan validates one to five constrained command strings.
  application/assistant_tools.py sequences L2 reviews and L10 execution.
  English and Roman Urdu patterns, limited target reuse, explicit local
  planning and summaries, common credential masking, coding/Urdu model
  selection and streamed Ollama/Colibri chat with ordinary JSON fallback.
  No automatic model execution of tool output or remote tool planning.
- F. Windows DPAPI profile storage, three-sample enrollment, status, similarity,
  deletion, playback transcript suppression, quiet-frame gating and interruptible
  sentence playback. Other OS profiles remain session-only. This cannot
  authenticate users or guarantee suppression of background audio.
- G. Named control discovery, tab selection, browser document scrolling,
  selected monitor and active window vision, outcome reporting, reviewed retry.
  Visual fallback describes an approved image. Unverified button effects need
  inspection. Each step requires approval. No unattended browser agent.
- H. Combined daily brief with individual failure handling, optional session
  usage estimates, Windows startup inventory and Settings handoff, disk and
  process diagnostics, development tools and ports, reviewed stale temporary
  file recycling and individual tool permissions.
- I. Native tray, optional close-to-tray, current-user startup and Ctrl+Alt+N,
  animated floating orb, full-screen HUD and reduced-motion/polling mode.
  Start-Nina.cmd invokes the updated checks for Widgets, DPAPI and Send2Trash.
- No OpenUltron runtime dependency, mobile pairing, general autonomous agents,
  research scenario or SPS manifest change. See README for exact command
  formats and operating limits.
- Linux/offscreen verification on the fetched GitHub subset ran 304 tests.
  303 passed, one Windows SAPI skip, zero failures and one third-party
  pytest plugin deprecation warning. Includes 28 new checks. A loopback
  fixture streamed English and Urdu content and exercised two tool reviews
  through the Qt application. Offscreen tray construction and HUD/orb
  toggles passed. Full repository checkout unavailable.
- Pending Windows checks include launcher installation, DPAPI persistence,
  microphone and playback quality, tray and global shortcut behavior,
  UI Automation across real browsers, monitor capture and Recycle Bin.
  No live Google accounts or production models were exercised in this run.

### 2027-01-01 · Stages K–N supervised desktop expansion

Reviewed OpenUltron at `881ddba` as a design reference. Nina retains its
ten-layer SPS architecture and has no runtime dependency on OpenUltron.

- K adds a separate Playwright profile, DOM controls, tables, tabs,
  downloads, Windows shortcuts, window close requests, power and file moves.
  The launcher provisions browser and Git fallbacks.
- L adds live intent routing, reviewed browser replanning, visual descriptions,
  direct compatible chat streaming and session health observations.
  Guided execution remains browser-specific. Replanning is user-triggered.
- M adds speech preferences, focus, reviewed memory and timed briefing
  prompts. Gmail supports search, message and thread text, attachment
  metadata, reply suggestions and reviewed single-recipient send. Binary
  attachments and automatic threaded delivery are outside this implementation.
- N supports queued text transformations with isolated worktrees, local
  proposals, independent rules and regression checks, dashboard review,
  explicit activation and rollback. General source generation, dependency
  installation and autonomous execution remain outside this workflow.
- Linux/offscreen subset verification across runs yielded 316 distinct
  passes, one Windows SAPI skip and no failures. Initial 302 passes and
  two skips, then all 34 everyday tests passed after Google client setup.
  All 13 new tests passed including headless Chromium with intercepted HTML,
  actual Git worktrees, stale approval rejection and a mocked launcher.
  Pytest reported plugin/config warnings. Full checkout unavailable.
- Windows first installation, device controls, real speech, production
  model endpoints and live Gmail/OAuth remain unverified. No mail sent.

### 2027-01-01 · Desktop navigation and visual refresh

Chat and Voice share a motion-aware canvas. Tools groups everyday tasks
and hides developer destinations until expanded. Desktop adds quick actions
and permission filtering. Nina Core adds a Skills view with a guided request
form and operations list. Actions use the existing review flow. Detailed
tool editors and research views retain their existing structure.
Linux offscreen subset verification yielded 317 passes, one Windows SAPI
skip and one third-party deprecation warning. Rendered at 1280×800 and
960×640. After separating the form from skill details on compact screens,
reran navigation and research dashboard tests (3 passed). Windows DPI,
live audio and GPU performance still need native verification.

### 2027-01-01 · Consolidated navigation

Removed the separate Tools landing page and second job list. Nina Core owns
Workspace, Research evidence and Text skills. Voice ID lives in Voice & Audio.
Memory labels distinguish task skills and relationships from text skills
and the code graph. Active Nina uses the same review controls in an in-app
dialog that background entry points use in a standalone window. Escape
cancels pending review. Results remain separate from conversation history.
Verified 100 targeted tests on Linux/offscreen, with a pytest plugin warning.
Inspected 960×640 and 1280×800 layouts. Native Windows focus, audio and tray
behavior still need target-machine checks.
