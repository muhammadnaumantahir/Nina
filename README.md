# Nina

Nina is a voice-first, desktop-first personal AI assistant and a practical research
prototype of the proposed **Self-Programming Software (SPS) reference framework**.
It combines local and explicitly authorized cloud AI, voice, memory, vision,
productivity, computer/developer tools and controlled software evolution.

Nina's identity is defined in the SPS Software DNA layer. Basic identity questions
are answered inside the app, and the same identity is supplied to the selected
Brain model for wider conversations. **Settings → General** lists the Software DNA
components and Nina's working memory, personal facts, preferences, conversation
history, project knowledge and SPS experience. Each memory type shows its
storage source. The catalogs use the existing settings, chat, workspace and
research stores.

## Read these three documents first

| Document | Purpose |
|---|---|
| [README.md](README.md) | Product, locked research demonstration, dashboard design and setup |
| [AGENTS.md](AGENTS.md) | Canonical architecture, research invariants and mandatory development/evolution workflow |
| [docs/STATUS.md](docs/STATUS.md) | Living development inventory, verified evidence, limitations, next implementation steps and change log |

These are the only maintained Markdown documents. The implementation, tests,
architecture manifest and recorded experimental evidence are authoritative. Do not
mistake a folder, plan, mockup or example for a delivered capability. Start every
new AI development session with all three documents, reconcile them with the
current Git main and inspect relevant source/tests before editing.

## Locked research scope (21 December 2026)

Research: *Towards a Reference Framework for Self-Programming Software:
Characteristics, Layers, and Principles*. The theoretical contribution is the
proposed 12 characteristics, 10 design principles and 10 SPS layers. Nina is its
practical instantiation; the personal assistant is a meaningful bounded domain
for experiments, not the research contribution by itself.

Demonstrate **what Nina could do before, what changed, why change was required,
when it was triggered, how the software evolved, and whether the changed
functionality really works**. Show actual generated, changed and preserved code,
not merely LLM answers, settings changes, manually coded features or static
diagrams. The core thesis proof is an unmet real assistant task that leads to
verified executable capability growth, approval, activation in the running Nina
application without restart, and reuse on another request. Use safe, bounded
Task Management as the initial case study; do not use the multiplication example.

### SPS Research Dashboard — locked presentation concept

A native desktop research workspace in Nina's existing dark Qt/QML style.
Make it self-explanatory to a supervisor, with four navigation destinations:

| View | What it shows |
|---|---|
| **Evolution Journey** | Real chronological revision timeline from frozen Day 0 baseline: select any version/event, inspect added, improved, repaired, composed, adapted, retired or reverted capabilities, and compare before/after. |
| **Capabilities** | Searchable catalogue of original and evolved capabilities. Filter origin, operation, lifecycle/status and version; show stable capability ID, parent/component owner, first introduction, current active revision, lineage and evidence. Selecting a capability opens its evolution story. |
| **Code Graph** | Reuse the existing interactive L4 graph, extend with immutable baseline/revision snapshots and before/after diff: new, modified, unchanged, removed components, symbols and dependencies. Derive nodes/edges from actual source, manifests and registry. |
| **Experiments & Evaluation** | Repeatable scenarios, baseline versus SPS runs, objective pass/fail, timings, failure/recovery, traceability and principle adherence, with links to real evidence. |

**No separate Framework Overview screen.** Show characteristics, principles and
layer participation contextually inside an evolution event or experiment, where
users can inspect the supporting evidence. Do not duplicate the Code Graph,
create decorative filler dashboard tiles, or show made-up progress numbers.

Every evolution story must explain these four dimensions in plain English, with
the formal classification and evidence accessible on demand:

- **Why**: reason/pressure; evidence of actual functional deficiency, quality
  issue, environmental constraint, organizational/strategic need, adaptive
  learning, governance requirement or resource cost.
- **What**: growth scope, affected capability, source files and components; classify
  structural, behavioral, interface/interaction, data/knowledge,
  operational/coordination or scale/complexity change.
- **When**: actual trigger/time and context; e.g. deficiency, saturation, novelty,
  regulatory change, feedback, interaction, metric, proactive/reactive signal.
- **How**: mechanism and verified lifecycle; structural expansion, behavioral/
  generative evolution, abstraction/generalization, or pruning/stabilization.

The story links the trigger, goal, decision, candidate, tests, approval, activation
and observed outcome; display a before/after graph and source diff. Separate a
proposed candidate from verified, approved and *active* revisions. Adaptation and
reuse are not structural growth. Failed, rejected and rolled-back attempts remain
visible, but do not increase the current active capability count. Preserve readable
labels and distinguish status by words/icons as well as color. Start with a compact
summary and progressively disclose code, trace and raw validation evidence.

Suggested UI walkthrough: select baseline → select growth event → inspect
Why/What/When/How → view component delta → examine verification and governance →
demonstrate the new capability on another request → compare experimental results.
Open **Settings → Research evidence**. The four destinations now render
actual locally captured baseline, lifecycle events, registry revisions,
historical graph and source deltas. Refresh after task research actions.
Experiments & Evaluation displays recorded S1–S6 results, comparison rates,
scenario timings, rejected candidates, rollback, reuse stability, traceability
and scoped principle checks; it is empty until a trial runs. The earlier dashboard
image is a design concept, not evidence of implementation.

### Research scenarios and evaluation

Use a disposable, resettable Nina task domain and fixed test fixtures. The
baseline has ordinary task creation/reminders and does not contain the requested
priority capability. Freeze actual source, active registry, model configuration,
test contract and hashes before the trial. Fixture-model runs verify the
mechanisms with deterministic responses; they are not live AI experiments.

| ID | Scenario | Observable acceptance |
|---|---|---|
| S1 | Context adaptation | Selected resource/context policy changes; task output remains valid, executable source hash unchanged. |
| S2 | Capability creation | Ask Nina to prioritize persisted tasks using a fixed deadline policy; gap detected, candidate new module generated, independently verified, approved and activated without restart; real task workflow uses it on a second invocation and after restart without regeneration. |
| S3 | Capability improvement | Repeated bounded task-importance feedback is recorded; evaluate alternatives and justify whether to reuse/adapt/improve/defer; approved new version enhances priority behavior while preserving the previous contract. |
| S4 | Capability regeneration | Inject a controlled fault in an isolated owned capability; detect a witnessed failure, repair the implementation, pass independent acceptance and regression tests, activate approved replacement. |
| S5 | Governance rejection | Attempt a forbidden policy/test-gate change; deny before mutation or activation; record reason and unchanged hashes. |
| S6 | Failed evolution / rollback | Inject failing candidate; preserve active stable version. Separately revert an approved active revision and prove prior behavior and registry are restored. |

S2–S4 are primary structural evolution experiments. S1, S5 and S6 validate
adaptation, governance and preservation. Use the same fixture inputs, acceptance
oracle and resource budget for a conventional rule-based adaptive counterpart
(no structural generation) and the SPS trial; document differences and repeat
runs. Record actual adaptation/evolution success counts and rates, candidate
failure and rollback rates separately, stability under repeated triggers,
traceability (rubric), and per-principle adherence with evidence and limitations.
Do not infer thesis validity from generic app tests or report hypothetical data
as measured results. The synopsis permits a reduced representative implementation;
scope and gaps must remain explicit.

Run paired scenarios in isolated directories (six scenarios per mode per
repetition, default three repetitions). Choose the research directory under the
data folder shown in Nina's Settings to see the recorded results in the app;
or use a separate directory as below. The user task database is not touched.

```powershell
python -m nina.sps run-experiments .nina-data/research --repeats 3 --fixture-model
python -m nina.sps run-experiments .nina-data/research --repeats 3 --ollama-model qwen3:4b
python -m nina.sps export-experiments .nina-data/research --full > nina-experiment-evidence.json
```

Run the fixture command first to check the workflow; it deliberately injects
one invalid candidate per SPS repetition. The second command requires an
installed local Ollama coding tag and interactive approval of each exact
candidate and rollback. No cloud calls or automatic live approvals. It records
actual outcomes even if a model fails or an approval is declined. Both modes
start from the same persisted fixture and bounds; the fixed-rule counterpart
can adapt the task read batching but cannot add or repair missing capabilities.
A zero denominator is N/A. Timings are observed wall time per scenario, not
isolated model latency or a performance guarantee; live timing includes review.
The evaluation is intentionally representative, not a comparison with all
conventional adaptive software. Export verifies every linked event and baseline
and optionally includes full trial evidence. Store locally, not in Git.


## Current application and technologies

Python >=3.11; Windows-first desktop with PySide6, Qt Quick/QML, Qt Multimedia.
The UI renders state and delegates logic to Python; the Brain and model gateway
are replaceable, outside the ten-layer count. The canonical hierarchy lives in
`src/nina/sps/architecture.py`; ownership and agent rules are in [AGENTS.md](AGENTS.md).

Nina currently offers text/voice chat, conversation/history, users' local notes,
optional prior-chat recall, settings and onboarding, local or approved cloud
inference, low-memory operation, image/screen/PDF analysis, confirmed desktop
and file actions, local tasks and reminders, developer and knowledge tools, and
supervised single- and multi-module Python evolution. Check [STATUS](docs/STATUS.md)
for the exact limitations, verification state, and research work still pending.

![Nina home](docs/screenshots/home-idle.png)

## Get started on Windows

On Windows x64, double-click `Start-Nina.cmd`. First launch needs internet.
The launcher reuses compatible 64-bit Python 3.11–3.13 or installs Python
3.12 for the current user. Windows may ask for approval to install the
Microsoft Visual C++ runtime. The launcher creates or updates a local
environment with desktop, AI and everyday packages. It downloads and
checks SHA-256 digests for the CAMPPlus Voice ID model, MediaPipe Gesture
Recognizer, whisper.cpp CLI and multilingual Whisper base model under
`%LOCALAPPDATA%\Nina\models`. Later launches reuse verified files.
A failed download can be retried by starting Nina again. No manual model
paths are required. On Windows, enroll once with `learn my voice`.
Google sign-in, optional Piper voices and an AI provider remain separate.

Manual setup (PowerShell):

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -e ".[desktop,ai,dev]"
python -m nina
```

Ctrl+K focuses Chat, Ctrl+N starts a new chat, Enter sends, Shift+Enter adds a line,
Space starts/finishes talking outside text fields, Esc cancels/stops.

### AI models and low hardware

In Settings → Models & API choose Ollama, Colibri or a configured API provider.
Ollama uses loopback port 11434, installed model discovery, explicit model
download, connection test and optional installed backup tag. Example:
`ollama pull qwen3:4b` (choose weights that fit the device; no performance guarantee).
Optional dedicated local tags for Urdu, vision and coding use the chat tag when
blank. Low memory limits normal chat history/context/output and requests model
unloading; it does not shrink weights. Voice follow-up uses short responses.
Colibri is an external disk-streaming/CPU inference integration: install
[Colibri](https://github.com/JustVugg/colibri), choose its supported model and run
`coli serve`; select Colibri (disk streaming), loopback `http://127.0.0.1:8000/v1`,
Find models and Test connection. Nina does not launch Colibri or download its
weights; RAM/disk/latency depend on the engine/model.

For Google Gemini, save the API key and allow cloud requests. Leave the model
override empty for Auto, or use **Find models** to pin a model manually. Auto
discovers compatible chat models, prefers stable Flash options and retries up
to two alternatives on model-not-found, generation timeout or upstream server errors. A model
that fails this way cools down temporarily. Account access and quota errors
are surfaced directly. The connection test reports the model that answered.

API routes include OpenAI-compatible OpenAI, Groq, OpenRouter, Together AI,
DeepSeek, Mistral and custom HTTPS endpoints, plus dedicated Anthropic and Gemini
codecs. Provider compatibility varies. Explicit cloud consent for the active
selection is required; changing destination invalidates consent. Local-only
requests must never silently go remote. API keys are stored in an approved OS
credential manager, not settings, SQLite, logs or Git. No external routing product
(FreeLLMAPI/OmniRoute) is required. Cross-provider automatic failover remains
unimplemented.

### Voice, memory and vision

For manual setup without the launcher, install whisper.cpp and place `whisper-cli` on PATH or set
`NINA_WHISPER_EXECUTABLE`. Configure a compatible local GGML Whisper .bin in
Settings → Voice & Audio → Offline speech model, or `NINA_WHISPER_MODEL`, and
restart. Use a multilingual model for English/Urdu. Optional Piper neural
playback in a separate Python environment: install `piper-tts`, set
`NINA_PIPER_PYTHON` to its executable and `NINA_PIPER_VOICES` to a folder with
matching ONNX + JSON files for [en_US-lessac-medium](https://huggingface.co/rhasspy/piper-voices/tree/main/en/en_US/lessac/medium)
and [ur_PK-aegis_female-medium](https://huggingface.co/mahwizzzz/piper-voice-ur-aegis-female).
Review model licenses. Windows SAPI fallback may lack Urdu. Missing local voice
deps leave text chat usable. Enable Hey Nina in Chat; after the wake phrase ask
within eight seconds. Optional six-second follow-up, interruption/stop, mute and
Esc; speaker echo and device performance need real verification.

Local notes and optional saved user-message recall are configurable in General;
pause/forget notes and delete histories separately. Prior replies can retain
recalled information. Start a fresh conversation before switching to cloud if
previous replies should stay private. Vision tools preview local files and
primary-screen capture; analyze a crop or chosen PDF page with a configured local
vision model. Hide private information before capture.

### Tools and current supervised evolution

- Tasks: local-time due date `YYYY-MM-DD HH:MM`, reminders while open/startup,
  dismiss/snooze; reviewed mail draft in external client and reviewed .ics export.
  No live provider sync.
- Desktop: individually confirm application/folder/HTTPS opens, selected Windows
  pointer/limited navigation keys/printable typing and reversible file operations.
  Clicks/keys are not undoable. No autonomous computer control.
- Developer: Python diagnosis, test discovery, approved single-file patch/undo,
  reviewed GitHub navigation/commit through authenticated gh; undo is local,
  not remote. Never run supplied code directly on the host.
- Knowledge: selected TXT/MD/CSV/Python <=1 MiB; text PDF <=32 MiB, 200 pages,
  extracted text <=1 MiB. Refresh/remove indexed copies. Optional local semantic
  mode with an installed embedding model (e.g. `ollama pull embeddinggemma`);
  at most 256 passages in batches of eight cached only in memory, automatic
  keyword fallback. Local Ask sends up to six distinct excerpts and paths to
  loopback Ollama/Colibri; optional Wikipedia receives the question only, not
  file contents. Verify cited evidence; trusted local server required.
- Evolution: use disposable copies of `examples/evolution/wake_before.py` +
  `examples/evolution/check_wake.py` or `examples/project_evolution` and
  `examples/nested_evolution`. Configure local coding model and Docker with
  `docker pull python:3.12-slim`. Nina Core → Workspace → Evolution or Project compares baseline
  and up to three model candidates against the same immutable suite in a fresh
  container. Review changes before explicit approval; file content hashes block
  stale writes. Project snapshot: <=96 Python files, 256 KiB total, 32 KiB/file;
  up to eight editable modules/8 KB editable context per proposal. Supports
  nested packages and src/tests layouts using standard library only; new modules
  in existing editable directories, no deletion/new directory/dependency install.
  Evidence and checkpoints persist locally in plaintext; reviewed recovery and
  export available. These external-project workflows are distinct from Nina's own restricted
  task-priority capability lifecycle below. Use only trusted code; tests and
  container limits do not prove security. Keep Git backups.

## Run and verify

```powershell
python -m pytest
python -m nina.sps components
python -m nina.sps code-graph
python -m nina.sps capabilities
python -m nina.sps freeze-baseline .nina-data/research
python -m nina.model_gateway models
python -m nina.verify
python -m nina.verify --live --project --embedding-model embeddinggemma
python -m nina.verify --voice
```

The component, graph and capability commands output read-only JSON. The explicit
`freeze-baseline` command runs the trusted disposable task fixture, including
the absent priority operation, and stores one immutable, hash-checked Day 0
snapshot of source, graph, manifest, active task registry and acceptance results
in the selected local directory. Run it before an evolution trial; repeat calls
return the original snapshot. No model or private task data is used by this
baseline. The existing task UI dispatches nine registered baseline operations.
Nina Core → Workspace → Tasks → Prioritize tasks now performs a real registered capability
lookup/dispatch. When the priority capability is absent, Nina records the
witnessed gap, alternatives, decision, baseline link and unchanged active
registry in a local append-only hash-chained research ledger. No task titles
or private prompts are recorded. Configure a local coding model, choose
**Generate candidate**, inspect the exact module, independent oracle checks
and local STATUS delta, then explicitly approve or cancel. On approval, Nina
stores the module and registry revision atomically as local evidence and binds
a restricted expression interpreter, without importing or executing arbitrary
generated Python. Prioritize tasks again to classify real saved tasks as due,
scheduled, undated or completed; the approved revision is restored after
restart. **Revert priority** restores the previous approved revision (or removes the
first generated capability), without deleting evidence. With a priority revision
active, mark distinct unfinished tasks as important, then choose **Evaluate
feedback**. Two distinct, still-relevant unserved signals justify a proposed
importance extension; the original deadline categories are retained and high
importance sorts ahead within the same unfinished category. **Test isolated
repair** injects a controlled fault into a copy, records the failed oracle, and
allows a separately reviewed replacement; the stable active module is not
faulted. Candidate, approved and reverted revisions now retain exact source-derived
graph snapshots and a trusted unified STATUS patch staged before review.
Changes to the protected source or the documentation base block approval.
Installed copies without a checkout stage a local status projection; a
checkout's canonical STATUS is read to prepare a review patch, never silently
modified. The atomic local evidence transaction is not a repository push.
Model-produced source is restricted to a bounded pure-expression AST (one
deadline function, plus one importance function for the improved contract); this does not authorize unrestricted Python or third-party plugins.
Low-memory task listing selects a bounded SQLite read batch (2 rather than 64
rows); the complete output remains available and no source changes. This is
not a measured whole-app memory reduction. Live model and Windows acceptance
still require verification.
The model command requires a local
Ollama instance. `--live` exercises trusted disposable samples, Docker, GitHub
CLI read, Wikipedia and configured local model; `--project` exercises nested
project repair/recovery; `--embedding-model` tests synthetic semantic retrieval;
`--voice` uses microphone and playback explicitly. Nonzero readiness exit means
at least one integration is not ready. See [STATUS](docs/STATUS.md) for outstanding
device acceptance. The test suite can run offscreen without physical audio devices.

Data stays in the per-user application data folder (e.g. `%APPDATA%\Nina\Nina`):
conversation/knowledge/task/evolution SQLite and settings JSON; secrets are OS
credentials. Copying the repository does not copy runtime data or models. Keep
private material, credentials, databases, downloaded weights and logs out of Git.
Source code does not yet declare a project license; bundled Inter and DM Sans
fonts have SIL OFL notices under `src/nina/assets/fonts/`.

### Nina Auto cloud routing

In **Settings → Models & API**, select **Nina Auto (cloud providers)**. In
**Cloud providers**, choose a provider and save its API key. Repeat for each
provider you want to add. Use each provider's switch to pause or enable it.
Enable **Allow cloud requests** to let Nina send recent chat turns to enabled
providers. **Test connection** shows which provider and model answered.
Nina contacts provider APIs directly and retries with other enabled providers
or models when a route is unavailable. Free quotas and trial balances depend on
your provider account.

## Desktop layout

The sidebar opens New chat, Search chats, Voice, Nina Core and Settings.
Speak captures one message. Voice opens a dedicated view with captions.
Use Quick actions for common commands. When Nina is active, the same review
panel opens inside the app for chat and voice. The tray can open it separately
when Nina is in the background. Escape dismisses review and cancels pending
work. Results stay in the panel. Settings groups voice enrollment under
Voice & Audio and tool permissions under Permissions.

**+ Attach** sends the text of one PDF or text file with your next message
(up to 14,000 characters; the composer says when only part of a file was read, and
names the provider if it will leave this computer). Chat history keeps the file
name, not its contents, so attach it again for a follow-up about the file.

**Nina Core** is a three-step walkthrough built only from recorded evidence:
Evolution (day by day), Capabilities and Code Graph. Open Workspace there for
tasks, file and screen inspection, desktop controls and developer workflows.
Research evidence and Text skills are also in Nina Core. Memory and brain
stays in Settings.

## Memory and brain

Open **Settings → Memory and brain → Memory** to add a subject, relationship and value, for example
`Atlas → uses → Python`. Choose a type, confidence, importance and optional
expiry. **Extract fact** drafts fields from simple sentences such as
`Atlas uses Python`. Review and save to confirm. **Needs review** flags possible
duplicates and entries untouched for 90 days. Working entries live in the open session. Short-term entries default to
one day. Other entries persist until removed or expired. **Graph** follows the
relationships you saved. Choose a node to see related entries.

The local SQLite file `nina-core.sqlite3` stores persistent entries in plain
text in Nina's data folder. Local chat can recall up to three matches when
memory is enabled. General settings still manage the original notes and history.
Use **Reminders** to manage the separate tasks scheduled from prospective entries.

**DNA** shows the source-defined identity and capability contracts. Approving a
response style creates a revision. Restore creates a new revision from a previous
style. **Brain** shows Nina Auto attempts, timing and helpfulness ratings for
general, coding and Urdu prompts. Balanced routing ranks available models using
the last ten matching samples within the latest 100 attempts. The database keeps
up to 500 attempts containing routing metadata. **Task skills** shows the active
task registry and per-revision action counts. **Evolution** opens the supervised
task, module and project workflows and recent research evidence.

## Desktop tools · Windows

The Windows launcher installs the adapters. For manual setup use
`python -m pip install -e ".[desktop,ai,everyday]"`. No OpenUltron installation,
server or shared data is used. Open **Ctrl+Shift+D** after onboarding, or ask
for **desktop tools** in chat. Quick actions accepts commands directly
without adding them to chat history. Ordinary chat and voice commands follow
the existing conversation history policy. Use the panel for private text.

The local parser handles English and Roman Urdu commands. Other chat
continues through the configured Brain. Review the action in the panel and
press **Approve once** within 45 seconds. Stop cancels pending work and
discards late results. Already issued device or remote actions can finish.

| Try | What happens |
|---|---|
| `time`, `waqt batao`, `pc health`, `battery kitni hai` | Local clock or CPU, RAM, disk and battery report |
| `volume 40`, `awaaz kam kar do`, `brightness 60`, `mute` | Windows audio, first display brightness or mute toggle |
| `next song`, `previous song`, `play pause`, `music roko` | Media keys, including a play/pause toggle |
| `calculator kholo`, `open notepad`, `open website https://example.org` | Existing allowlisted desktop actions |
| `read clipboard`, `file dhoondo invoice` | Text preview or up to 20 filename matches in Desktop, Documents and Downloads |
| `morning briefing` | Local date, time and up to ten open tasks. Reminder notifications work while Nina runs, including minimized |
| `web search lunar eclipse`, `latest news`, `mausam Sargodha` | DDGS results or Open-Meteo weather. Approved queries leave the computer |
| `read screen explain this error`, `camera describe this object` | One primary screen capture after three seconds or a webcam frame, analyzed through the selected local Ollama vision route |
| `pilot windows`, `pilot inspect TITLE`, `pilot read TITLE` | List windows, inspect accessible controls or read visible browser items |
| `pilot focus TITLE`, `pilot maximize TITLE`, `pilot minimize TITLE`, `pilot restore TITLE` | Change an exact window's state and check the result |
| `pilot point TITLE \| NAME`, `pilot click TITLE \| NAME`, `pilot tab TITLE \| NAME` | Move the visible pointer, invoke a named control or select a browser tab |

Pilot operates one step per approval. Substitute the exact title and label.
Use a harmless test window first. Moving the mouse interrupts guided movement.
Press Escape twice within 700 ms during Windows Pilot to cancel pending input.
Generic button effects can be irreversible and must be checked in the app.
Browser support depends on exposed Windows UI Automation controls in Chrome,
Edge, Firefox or Brave. No unattended browsing or generated scripts.

### Optional local models and accounts

- To override the automatic download, set `NINA_SPEAKER_MODEL` to a local sherpa-onnx speaker embedding model.
  Choose `learn my voice` and record three samples using the configured
  Whisper microphone. Dismiss each sample notice. After enrollment, Windows protects the
  three speaker embeddings with the current user's DPAPI key. Use
  `voice status` to check enrollment and last similarity, and
  `forget my voice` to remove the profile. Other systems keep the filter
  in memory for this session. It is a convenience filter and grants no permissions.
- To override the automatic download, set `NINA_GESTURE_MODEL` to a compatible MediaPipe Gesture Recognizer
  .task file. Approve `watch for open palm` for a 30-second local camera
  session. An open palm stops speech. Use Stop to end monitoring early.
- Enable Gmail and Calendar APIs for your Google desktop OAuth client.
  Point `NINA_GOOGLE_CLIENT` at its JSON outside the repository. Approve
  each operation and authorize in the browser. Credentials use a native OS
  keyring. `check gmail` lists up to five unread subjects. Use
  `gmail draft address@example.org | Subject | Body` for an unsent draft.
  `check calendar` lists today's primary calendar. Use
  `calendar add 2027-01-15T09:30 | 30 | Planning` for a local-time meeting
  lasting 30 minutes. Choose `disconnect google` to clear local credentials.
  Revoke permissions separately in Google account settings.

## Everyday assistant · Stages E–I

Run `Start-Nina.cmd` after pulling changes. Open **Ctrl+Shift+D** and choose
**Preferences** for the orb, HUD, startup and each tool permission. New
desktop options default to off. The launcher checks Windows and Recycle Bin
dependencies in addition to the existing local models.

### E · Plan and review

Try `Mera laptop slow chal raha hai` or `pc health phir list monitors`.
Direct commands work without a language model. For an open-ended request,
enter `plan check my RAM and list browser windows`. With Ollama or Colibri
selected, approve a local planning request. Nina accepts up to five supported
commands and shows the next target before execution. Review the result,
select **Next step**, then approve or stop. Each approval expires after 45
seconds. Unknown operations cannot be added by model output.

Use `summarize results` to review and send the recent tool results to the
local model. Stop clears the panel's action context. Common key and password
patterns are masked in tool output, recorded user text and cloud chat input.
This filter cannot detect every secret. Keep credentials out of chat.
Local chat supports Ollama NDJSON and Colibri SSE, with ordinary JSON fallback.
Configured Ollama coding and Urdu models can handle matching requests.
Cloud chat retains the provider-specific response path.

### F · Voice

Open Settings → Voice & Audio, choose **Enroll voice**, approve, then record three separate
mic samples. A save failure leaves only the current session active. Check
**Voice ID** for status and the latest cosine similarity. This value is not
a probability. The filter gates quiet frames and suppresses recent matching
playback transcripts. It does not provide acoustic echo cancellation. Speech
can start at a sentence boundary during local streaming. Use Escape to cancel.

### G · Pilot and displays

| Command | Result |
|---|---|
| `pilot discover Save` | Find accessible named controls across up to 20 windows |
| `pilot inspect TITLE` then `click Save` | Reuse the inspected window title in a separately reviewed request |
| `pilot tab TITLE \| TAB` or `pilot scroll TITLE \| down` | Select an accessible browser tab or scroll one visible document |
| `list monitors`, `monitor 2 explain this error` | Select a display by its current number |
| `active window describe the toolbar` | Switch to the target during the three-second countdown for local vision |
| `retry step` | Review a failed Pilot target again after checking what happened |

Visual fallback is a manually approved description. It never clicks guessed
coordinates. Browser support depends on Windows UI Automation. After an
ambiguous result, inspect the application before repeating an action.

### H · Daily work

- `daily brief Sargodha` requests weather, news, unread subjects, calendar and
  local tasks. Disabling any required tool blocks the combined request.
  Unavailable services are marked individually. `morning brief` stays local.
- `analyze performance`, `disk analysis` and `developer status` inspect RAM,
  CPU, local volumes, development executables and selected listening ports.
  A listening port does not prove which service owns it.
- `startup apps` lists Windows Run entries. `manage startup apps` opens
  Windows Settings for user-controlled changes.
- `app usage` reports optional session-only foreground application samples.
  Counts are estimates. Disabling sampling clears the totals.
- `review cleanup` previews up to 30 top-level temporary .tmp files older
  than seven days. Nina checks identities again before sending approved files
  to the Recycle Bin. It skips links and leaves nested directories alone.

### I · Desktop modes

Enable close-to-tray to keep reminders running. Choose **Quit Nina** from
the tray to exit. The optional global **Ctrl+Alt+N** opens Desktop tools.
Windows sign-in startup uses a current-user entry pointing to this checkout.
Disable it before moving the folder. Click the animated orb to open tools.
Exit the full-screen HUD with Escape. Low power stops the orb animation and
changes usage sampling from five to thirty seconds. Background operation
does not enable unattended control or continuous microphone capture.

## Supervised desktop commands · K–N

Run `Start-Nina.cmd` on Windows x64. It installs Playwright, uses Edge or
Chrome if available and downloads Chromium otherwise. If Git is missing it
installs checksum-verified MinGit for Nina under local app data. First setup
needs internet access. No OpenUltron installation or service is required.

### K · Dedicated browser and Windows

Use `browser open https://example.org`, then `browser read`. The separate
persistent profile keeps cookies between sessions. Use `browser tabs` before
`browser tab 2`. Other commands include `browser table`, `browser click Save`,
`browser fill City | Sargodha`, `browser select Country | Pakistan`,
`browser download Export` and `browser close`. Review exact labels and the
site before acting. Enter passwords and payment information yourself.
Downloads stay under Nina's data directory. Inspect them before opening.

Use `list apps`, `launch app NAME`, `close window EXACT TITLE` and
`move file ABSOLUTE PATH | DESTINATION FOLDER`. Moves use Desktop,
Documents or Downloads and reject conflicts. Save work before approving
`lock computer`, `sleep computer`, `restart computer` or `shut down computer`.

### L · Guided actions

Ask for weather, unread mail, the next meeting or current prices to review
a corresponding lookup. `guide browser GOAL` sends page text to a local
model for one proposed step. Review each step, inspect the result and use
`replan` for a fresh observation. Nina limits each session to five rounds
and rejects duplicate proposals for the same page state. A changed page
does not prove a transaction succeeded. Verify before retrying.
`browser visual` and `locate on page LABEL` use a local Ollama vision model.
Inputs are masked but other private page content may remain visible.
`provider health` reports observed direct chat latency and errors in this session.

### M · Personal settings and mail

Try `learn word get hub | GitHub`, `pronounce Nina | Neena`, `show vocabulary`,
`forget word Nina`, `voice sensitivity 0.60`, `voice status`, `focus mode on`
or `focus mode off`. With memory enabled, try `remember fact Nina | runs on | Windows`.
`schedule daily brief 08:30 Sargodha` offers a review while Nina is idle
and running during that minute. Use `cancel daily brief` to stop it.

After Google setup, use `mail search is:unread`, `mail read ID` or
`mail thread ID`. Nina displays plain text and attachment names and sizes.
`suggest reply` generates local draft text. To send a separate message,
enter `mail send recipient@example.org | Subject | Body` and check the review.
Sending needs separate Gmail consent. Check Sent after an uncertain response.

### N · Reviewed text skills

1. Enter `build skill slugger | slug | Hello World | hello-world`.
2. Approve `build next`. Explicit operations can be joined with `then`.
   A local model can propose operations for a natural-language goal.
3. Open **Nina Core → Text skills** or enter `review job 1` using the displayed ID.
4. Approve `activate skill 1`, then try `use skill slugger | My Article`.
5. Use `rollback skill slugger` to restore the previous version or remove
   the first activation. Use `cancel job 1` for pending work.

Examples persist locally. Avoid sensitive data. The isolated Git worktree
stores a JSON recipe with up to six built-in text operations. Schema,
determinism, user examples and inherited regression cases are checked before
activation. Jobs cannot install dependencies or execute generated Python.
