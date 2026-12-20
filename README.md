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

The desktop gateway can choose a configured Ollama, Colibri or API route and test the selected model. It does not automatically fail over to another provider. An optional backup model retries a failed chat once on the same Ollama server. Cross-provider routing and health monitoring remain future work. Nina does not depend on FreeLLMAPI or OmniRoute.

Use **Ollama** for local-only chat. Cloud routes require an explicit per-selection permission in Settings and may incur provider charges. Selecting a different provider, model or endpoint clears permission. API keys are stored in the operating system credential manager; settings keep only a reference, a masked hint and, for a custom API, the endpoint to which the key belongs.

## First milestone

The current desktop milestone supports real text chat with an optional local voice pipeline:

1. Capture microphone audio.
2. Transcribe speech through a replaceable speech-to-text adapter.
3. Route the turn through the desktop controller and the active provider configuration.
4. Generate a response with local Ollama or the explicitly approved API provider.
5. Synthesize and play the response through a replaceable text-to-speech adapter.
6. Display live listening, thinking, speaking, transcript, mute and interruption states in the desktop UI.

When local speech dependencies are unavailable, live providers remain usable in text mode. The explicitly labelled Demo Preview keeps the scripted onboarding experience.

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

The desktop assistant, provider configuration, and read-only Code Graph are runnable. Placeholder modules for autonomous source research, skill evolution, versioned activation, and rollback are not implemented capabilities. The thesis experiment does not use the multiplication case.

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

## Desktop UI (current implementation)
A voice-first personal AI assistant for the desktop, built with **Python + PySide6 + Qt Quick/QML**.

This repository implements the UI/UX design specification ("NINA — Desktop Application UI/UX Design Specification").
The Home workspace offers a responsive transcript, prompt starters, a multiline composer, and a visible model route.

![Home — idle](docs/screenshots/home-idle.png)

![Conversations](docs/screenshots/conversations.png)

![History](docs/screenshots/history.png)

![First launch](docs/screenshots/onboarding-welcome.png)

![First launch: microphone](docs/screenshots/onboarding-microphone.png)

![Settings: AI Configuration](docs/screenshots/settings-ai.png)

![Settings: Voice & Audio](docs/screenshots/settings-voice.png)

### Status

| Area | State |
| --- | --- |
| Design tokens (`Theme`), icons, reusable components | Done |
| Frameless window, sidebar (collapses below 1280 px), title bar, status chips | Done |
| Home: idle, listening, thinking, speaking, error, initializing | Done |
| Signature **Lumen Ribbons** visualization (Canvas v1) | Done |
| Assistant state machine (`AssistantController`) | Done, unit-tested |
| Microphone level meter + device info (Qt Multimedia) | Done |
| Text models | Local Ollama plus explicit-consent API routes; live credentials are not required by tests |
| Speech | Local whisper.cpp recognition, optional Piper voices for Urdu and English, Windows SAPI fallback |
| Code Graph | Interactive, read-only Python dependency explorer |
| **Conversations**: saved transcripts (SQLite), list, search, open and continue, rename, delete | Done, unit-tested |
| **History**: all conversations grouped by day, search, select mode with bulk delete, clear all | Done, unit-tested |
| **Settings**: Voice & Audio, Models & API, General. Saved to disk, validated, applied live; API keys go to the OS credential manager | Done, unit-tested |
| **Onboarding**: first-launch Welcome, Microphone (live test), AI and Ready steps; skippable, can be re-run from Settings | Done, unit-tested |

See [docs/ui-architecture.md](docs/ui-architecture.md) for the original desktop design foundations.

### Run

On Windows with Python 3.11 or later, double-click **Start-Nina.cmd**. The first run creates
a project virtual environment and installs desktop dependencies over the internet. Later runs
reuse it. For manual installation, activate the environment before invoking the module.

```bash
python -m venv .venv && source .venv/bin/activate   # Windows: .venv\Scripts\activate
pip install -e ".[desktop,dev]"
python -m nina          # or: nina
```

Keyboard: `Ctrl+K` focuses Chat, `Ctrl+N` starts a new chat, `Enter` sends, and `Shift+Enter` adds a line. Press `Space` to start or finish talking when focus is not on an input or button, and `Esc` to cancel or stop.

Chat uses the same workspace in Demo, Ollama, and API modes. The central voice core responds to the assistant’s state, then makes room for the conversation once you send a message. **Settings → General → Reduce motion** keeps the core still. The model panel shows where replies come from. Use **Copy** on a reply to copy it as plain text. An unsent Chat draft survives a visit to Settings while that conversation stays open; it is not saved across app restarts.

### Data

Conversations are stored in a local SQLite database (`conversations.db` in the per-user app data folder, e.g.
`%APPDATA%/Nina/Nina` on Windows). The database stays on the device. Approved API requests may include recent conversation turns. Deleting a conversation in the app removes it
from the database; `Conversations.clearAll()` removes all of them.

#Settings are saved as JSON (`settings.json`) in the same folder. API keys are **never** written there: they go to the
operating system's credential manager (ADR-0004), and the file keeps only a reference and a masked hint. If no secure
backend exists, saving a key is refused instead of falling back to a file. Nina keeps a damaged settings file as
`settings.json.bak` and starts with defaults.

## Test

```bash
pytest          # state machine + offscreen QML smoke test (no display or audio device needed)
```

### Layout

```
src/nina/
  app.py                 entry point and wiring
  core/                  state machine, service interfaces, demo services,
                         conversation store (SQLite) and Qt models
  audio/                 level meter, device info (Qt Multimedia)
  qml/Main.qml           window, navigation, shortcuts
  qml/Nina/              QML module: Theme, components, RibbonField, HomeScreen
  assets/fonts/          Inter and DM Sans (SIL OFL)
tests/
docs/
```

### Licenses

Code: add your project license here. Bundled fonts Inter and DM Sans are under the SIL Open Font License
(see `src/nina/assets/fonts`).

## First SPS and local model tools

These terminal commands require no paid API or desktop voice setup:

```bash
python -m nina.sps components
python -m nina.sps code-graph
python -m nina.model_gateway models
echo "Hello Nina" | python -m nina.model_gateway chat qwen3:4b
```

The first two export read-only JSON. The last two require Ollama running on
`127.0.0.1:11434`; use a model you've already installed (e.g. `ollama pull qwen3:4b`).
This local-only route refuses HTTP redirects and does not use system proxies or cloud fallback.
The desktop also supports real text routes; the terminal command above remains a local-only smoke path.


## Connect a model in the desktop app

Open **Set up AI** in Chat, or **Settings → Models & API**.

- **Local Ollama:** Start Ollama. Leave its address blank for loopback port 11434. Refresh the
  installed list or enter a tag such as `qwen3:4b` and choose **Download**. Select a model
  and choose **Test connection**. Optionally enter a different installed tag under **Backup model**.
  **Chat preferences** saves up to 500 characters in local settings across conversations.
  Nina adds this field only to local chat prompts. Clear the field to remove it from future prompts.
  Previous chat replies can reflect these preferences. Use a new chat before switching to an API
  if you want to keep those replies private. Use local model tags for offline operation. A download uses disk space and internet, not a paid API.
- **API providers:** Select OpenAI, Groq, OpenRouter, Together AI, DeepSeek, Mistral, Anthropic,
  Google Gemini or a custom HTTPS OpenAI-compatible endpoint. Enter the provider model ID and
  save the API key in OS credentials if required. Enable **Allow cloud requests** to send chat.
  A connection test sends a short separate prompt and can use provider credits. Cloud requests
  can include recent turns from the open conversation; they never include unrelated history.
- **Local voice:** Install whisper.cpp and add its `whisper-cli` directory to PATH or set
  `NINA_WHISPER_EXECUTABLE` to its executable. In **Voice & Audio → Offline speech model**,
  choose a compatible GGML Whisper .bin file and restart. Clear the selection and restart to use
  `NINA_WHISPER_MODEL` instead. Selecting a file checks its path and size. Actual decoding
  requires a valid model and a working microphone.
  Nina detects pauses for local chat. Choose Auto, English or Urdu in Voice & Audio.
  English and Urdu generally start faster than automatic language detection. Use a
  multilingual Whisper model for Urdu. Check sound quality on the target microphone.

### Local playback on Windows

Nina prefers a female Windows SAPI voice when available. For optional neural playback,
install `piper-tts` in a separate Python environment (tested with 1.9.2) and set
`NINA_PIPER_PYTHON` to the absolute path of that environment's Python executable.
Set `NINA_PIPER_VOICES` to the folder containing both pairs below, then restart Nina.

- [Lessac](https://huggingface.co/rhasspy/piper-voices/tree/main/en/en_US/lessac/medium)
  uses `en_US-lessac-medium.onnx` and `en_US-lessac-medium.onnx.json`.
- [Aegis](https://huggingface.co/mahwizzzz/piper-voice-ur-aegis-female)
  uses `ur_PK-aegis_female-medium.onnx` and `ur_PK-aegis_female-medium.onnx.json`.

Review the licenses before redistribution. Nina does not download these dependencies.
Piper runs in a local process and plays through the selected speaker. It releases its
models after 90 seconds of inactivity. Turn off **Natural offline voices** to use
Windows speech on the system default device. Windows speech may lack an Urdu voice.

Source, tests and the launcher live in the checkout. Windows stores per-user settings
and SQLite data under `%APPDATA%\Nina\Nina`. Credentials stay in the system keyring.
Copying the checkout alone does not include your models, voice runtime or conversation data.

## Local inference on limited RAM

Open **Settings → Models & API**. Select a local provider, then enable **Low memory**.
The switch is shared by local routes. Nina keeps recent complete exchanges within a
3,000-character history budget and requests up to 256 generated tokens. Long prompts
can still exceed a model's context window. These limits do not shrink model weights.

- **Ollama** requests a 2,048-token context and unloads the model after a reply.
  With hands-free follow-up enabled, voice turns request a 90-second keep-alive
  and up to 96 generated tokens. Use **Models & API** to assign optional local
  Ollama tags for Urdu voice, images and coding. Blank fields use the chat model.
  A larger model may improve language quality but switching weights adds latency.
- **Colibri** uses the external [Colibri engine](https://github.com/JustVugg/colibri).
  Install it separately, select a supported model using its setup and start its local
  server with `coli serve`. Colibri handles CPU inference and reading experts from
  disk where supported. Nina does not download these weights or launch the server.
  Select **Colibri (disk streaming)**, leave the address blank for
  `http://127.0.0.1:8000/v1`, choose **Find models**, select the served ID and
  **Test connection**. This adapter expects an unauthenticated loopback server.
  Keep it bound to loopback. Chat requests wait up to ten minutes and never retry in
  the cloud. A large model can still exceed available disk or RAM.

## Hands-free preview and local notes

With Whisper configured and a local model selected, choose **Enable Hey Nina** in Chat.
Say “Hey Nina, what is a compiler?” or say “Hey Nina” alone, wait for Listening,
then ask your question within eight seconds. Nina uses a short rolling audio buffer
and transcribes speech after a pause. A standby capture resets after 30 seconds.
Unmatched wake attempts are discarded. A recognized command enters conversation
history. Esc, mute, leaving Chat or losing window focus disables wake listening.
While Nina thinks or speaks, say “Hey Nina” to ask another question or “Hey Nina, stop”
to cancel. The Interrupt button also works. Speaker echo and gaps during decoding can
cause missed requests. Use headphones when testing interruptions.

**Settings → General → Local memory** stores up to 4,000 characters of plain text.
Save one fact per line. Up to three matching notes are supplied to a local model.
Clear the field and save to remove notes. History deletion and note deletion are
independent. Optional Recall past conversations in General is off by default. When enabled,
Nina matches up to three excerpts from recent saved user messages in other chats
and provides them only to local models. Pause memory to disable both note and
history recall. Deleting history removes its source. Previous answers may include
recalled facts, so start a fresh conversation before switching to a cloud provider
if those answers should stay private.

See [the ten delivery phases and their SPS component owners](docs/PHASES.md).

### Present the architecture

Open Code Graph. Expand any of the ten layers or search for a nested component
such as `wake_phrase` to reveal its ancestors. Select a component for its source
path, child components, imports and symbols. **All files** switches to Python modules.
A package in this tree indicates structure, not feature readiness.

With wake listening enabled, say “Hey Nina, stop” during playback. The offline
recognizer checks short windows, so the response can lag and speaker echo can
interfere. **Voice & Audio → Hands-free follow-up** optionally accepts one six-second
utterance without a wake phrase after a spoken request. Background speech during
this window may enter local chat history. Disable with Esc. Under **General**,
pause recall without deleting notes or press **Forget** and confirm on a single
saved note. Save outstanding edits first. Forgetting does not rewrite earlier chats.

### Tools preview

Use **Tools** to preview a PNG/JPEG or UTF-8 TXT, Markdown, CSV or Python file.
**Capture screen** takes one full primary-screen snapshot after three seconds.
Hide private material before capture. Choose **Analyze** to send the preview and
question to the configured Ollama endpoint. Use a locally installed vision model
for pictures and screenshots. Nina does not add these previews to chat history.
**Clear**, changing provider or leaving Tools discards the preview. Ollama may
truncate long inputs, particularly in low-memory mode.

**Desktop actions** can open a chosen local folder, an HTTPS address, or Windows
Calculator or Notepad. Review the destination and confirm each action separately.
The model cannot initiate these operations. Cancel before confirmation to discard
the request. The OS controls the destination after launch.

### Documents and desktop controls

Select an unencrypted PDF (up to 32 MiB) and navigate by page. Analyze sends
only the current page's extracted text (up to 32,000 characters), or its rendered
image for scanned pages. Drag over any image preview to crop before analysis.
Cropping discards extracted text. Restore page reloads the original PDF page.
Screen capture is a full primary-screen snapshot in memory before selection.

Copy or rename a regular file within its directory, keeping its extension.
Copy is limited to 64 MiB. Confirm the exact paths. Undo applies to the most
recent file operation in this session, provided the file has not changed.
Windows controls target a selected window by process, handle and title. X/Y
are relative to its client area. Try Move pointer before Left click. Keyboard
actions include Home, End, Page Up, Page Down and confirmed printable Unicode text.
Focus the intended field before sending text. No Enter or shortcuts are injected. Clicks and keystrokes
cannot be undone. Only confirm when the intended target is stable.

### Tasks and developer tools

**Tools → Tasks** stores editable tasks in a separate local SQLite database beside the
conversation store. The optional due field uses local wall-clock time in
`YYYY-MM-DD HH:MM` format. Nina checks every 15 seconds while open and on startup.
Dismiss silences a reminder without completing the task. Reopening a completed
overdue task makes it eligible again. No system notification runs while Nina is closed.

**Tools → Developer** checks Python syntax and flags mutable default arguments
and bare exception handlers. It lists functions and candidate tests without
executing your source. Use Analyze to ask the selected Ollama model about a fix.
GitHub navigation previews repository, issue, pull request and Actions links
before opening the browser. No GitHub credentials or repository writes are involved.

### Mail, calendar and edits

Tools → Tasks previews a draft for one recipient. Send from the registered mail
app. Save a calendar event to a new .ics file and import it in your calendar.
Times are floating local times. No mail or calendar account is synchronized.

Tools → Patch accepts one UTF-8 Python file up to 32 KB. Review the diff and
confirm to replace the original. Review undo restores the last local version
until you leave Tools or load another file. External edits block both actions.

Run self-contained unittest.TestCase tests with Docker and a locally available
python:3.12-slim image. There is no fallback to running supplied code directly
on the PC. Only use trusted code. Container limits do not guarantee isolation
from every threat. For GitHub, authenticate the gh CLI first. Review GitHub
reads the existing Python file from main. Confirm commit writes exactly that
file using the reviewed blob SHA. A local undo does not revert remote commits.

### Knowledge and supervised proposals

Tools → Knowledge indexes selected UTF-8 TXT, Markdown, CSV and Python files up
to 1 MiB each in a local SQLite FTS5 database. Text PDFs up to 32 MiB, 200 pages
and 1 MiB of extracted text can also be indexed with page references. Scanned
PDFs without text require a separate OCR step. Keyword search is lexical and offline.
Optional semantic search matches meaning using a locally installed Ollama embedding
model. Install a model yourself (for example, `ollama pull embeddinggemma`),
select Ollama in Settings, turn on Semantic search in Knowledge, and enter its tag.
Nina checks the local model inventory before sending the question and document
passages to the configured loopback server; it does not download a model.
Use a trusted local Ollama server and do not index sensitive data unless you trust
its configuration. It embeds at most 256 passages in batches of eight, caches
normalized vectors only in memory for the session and invalidates them on source
refresh/removal or model digest changes. It falls back to keyword search with a
warning if the model is unavailable or returns invalid data. Larger collections
remain fully searchable using keywords. Initial embedding may take time on a CPU;
cancel to stop further requests.
Refresh after editing a source. Removing it deletes the indexed entries, not the
original file. Ask local AI sends the question, matching excerpts and their paths
to the selected Ollama or Colibri server. Use local model tags and avoid secrets.
Nina warns about missing or invalid numbered citations. Verify factual support against the displayed passages.

Tools → Patch → Propose sends the editor buffer and goal to that local server.
Use small files, especially in low-memory mode. Nina checks syntax and top-level
function/class names, then shows a diff. These checks cannot prove correctness,
safety or completeness. Stage replaces only the editor buffer. Inspect the
changes, test, and review again before confirming any file or repository write.
No proposal is executed automatically. Live retrieval and candidate quality
depend on the configured model.

### Supervised self-programming demo

In **Tools → Evolution**, try a disposable copy of the earlier wake matcher
`examples/evolution/wake_before.py`
with `examples/evolution/check_wake.py`. Ask for “Accept a hyphen between Hey and
Nina without changing other matching rules.” Use only trusted modules and tests.
Configure local Ollama or Colibri and Docker with python:3.12-slim already present.

Start comparison runs a baseline and up to three model revisions. Each gets a fresh
container and the same external unittest module using `import candidate`. The source,
tests and diagnostics go to the configured local model. No project directory is
mounted. Projects requiring other files or packages are out of scope. The same
non-empty test IDs must pass without skips before a diff can be confirmed.
Elapsed time is a single observation. Tests run in the same interpreter as the
candidate and cannot prove safety or correctness. Inspect the diff carefully.

Approval replaces only the selected file after checking both inputs. The original
source and report remain in plaintext in evolution.sqlite3 in the app data folder.
Reopen the same file to review and confirm rollback, including after a restart.
A changed file blocks stale writes. No automatic installation, restart or Git push.

Knowledge search combines up to six distinct numbered results from keyword or
semantic file matches, Nina's Python dependency graph and optional English Wikipedia extracts.
Wikipedia is off by default. When enabled it receives the search question
only, never the other excerpts. Offline failures leave local results available.
The graph is re-indexed for each enabled search. Verify citations against the
displayed passages before relying on generated claims.

### Verify your Windows setup

Run Start-Nina.cmd once to install the desktop dependencies, then close Nina.
From PowerShell in this repository run `.\.venv\Scripts\python.exe -m nina.verify`
to check local readiness. A nonzero exit status means at least one check needs attention.
Use `--embedding-model embeddinggemma` to test semantic retrieval against two
disposable synthetic passages rather than your real documents.

- Add `--live` for a read-only GitHub CLI request, an English Wikipedia lookup,
  a synthetic red image sent to the selected Ollama model, and a disposable
  repair and rollback using the local coding model and Docker. Preload the
  image with `docker pull python:3.12-slim`. The sample uses temporary files.
  Set a separate vision model if the chat model cannot read images.
- Add `--voice` only when ready to say “Hey Nina”. This uses up to four seconds
  of microphone input and plays a spoken confirmation after recognition.
- Window discovery checks visibility only. Verify pointer and keyboard behavior
  manually against a disposable window.

### Multi-module self-programming

Open **Tools → Project**. Copy `examples/project_evolution` to a disposable
folder, select it, and request: "Fix addition and extract the addition logic
into a new helper module." Review the filename list before starting. This
workflow supports nested standard-library Python packages and conventional
`src/` and `tests/` layouts, up to 96 Python files, 256 KiB total and 32 KiB per
file. The full snapshot runs in Docker through an in-memory package loader.
Choose existing editable paths (comma-separated) or let Nina rank modules
against the goal. Each revision is limited to eight editable modules and
8 KB of source, with bounded read-only test excerpts and diagnostics sent
to the configured local coding model. Hidden directories, caches, build
outputs and common virtual environments are excluded. Test folders and test
helpers are immutable. New modules must be in an existing editable source
directory. Deletion of existing modules and creation of new directories
are not supported. Non-Python resources, third-party dependencies and arbitrary
test runners are outside this workflow. The tests must be trusted and cannot prove safety
of model-generated code. Review every diff.

Nina compares baseline and candidate test IDs and retries up to three times.
Only approval modifies the project. Original and candidate snapshots and
test evidence are stored in plaintext in `project_evolution.sqlite3`. Each
file is published separately, so do not run or edit the project concurrently.
Reopen the same folder and choose Review recovery to undo the latest revision
or recover a partially applied revision. Conflicting external edits block
recovery. Keep Git backups. The sample does not modify Nina's installed code
automatically. Evolution history shows the latest 20 applied, reverted or
interrupted revisions, file and byte deltas, and exportable plaintext
evidence. A process lock prevents concurrent Nina revision operations.

Run `python -m nina.verify --project` after local model and Docker setup for
the disposable nested-package repair and recovery check. The manual nested example is in `examples/nested_evolution`. Coding requests use a
larger context and output allowance than ordinary low-memory voice turns.
Large projects and dependency installation remain outside this workflow.
