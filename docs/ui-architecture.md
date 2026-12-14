# Desktop UI architecture

This describes the current PySide6 + QML application (`nina.app`, `nina.core`, `nina.audio`, `nina.qml`). It sits
alongside the repository-wide module boundaries in [architecture/README.md](architecture/README.md). Moving it under
`interfaces/desktop/` and splitting the conversation store into a product module is a planned follow-up.

## Principle

Python holds all logic. QML only presents state and forwards user intent.

```
QML (presentation)  ──slots──▶  AssistantController (Python)  ──▶  SpeechRecognizer
        ▲                              │                      ──▶  AIProvider
        └──── properties/signals ──────┘                      ──▶  SpeechSynthesizer
                                       ▲
                                  LevelMeter (Qt Multimedia)
```

## Assistant states

`initializing → idle ⇄ listening → thinking → speaking → idle`, plus `error` and `disconnected`.
Interrupting while speaking returns directly to `listening`. Muted is a flag, not a state.
The controller exposes `state`, `level`, `muted`, `elapsedText`, `partialText`, `userText`, `replyText`,
`spokenWords/totalWords/progress`, `paused` and `errorMessage`, and the slots `toggleMicrophone`, `stopAndSend`,
`cancel`, `toggleMute`, `interrupt`, `togglePause`, `stopSpeaking`, `submitText`, `dismissError`.

## Conversations and persistence

```
AssistantController ──record(role, text)──▶ ConversationsController ──▶ ConversationStore (SQLite)
                                                   │
                                   QML: Conversations.conversations / .messages (list models)
```

- `core/store.py` is pure stdlib (no Qt): schema versioned with `PRAGMA user_version`, cascade delete, search over
  titles and message text (wildcards are escaped, so `%` and `_` match literally).
- `core/conversations.py` holds the *current* conversation. The first message creates it lazily, and its title comes
  from the first user message. `newConversation()` detaches so the next message starts a new one; `open(id)` makes an
  older one current so Home and voice keep appending to it.
- The assistant only needs an object with `record(role, text)` (`recorder=`). A failing recorder is swallowed, so a
  disk problem never interrupts the voice flow. Both the user's request and Nina's reply are recorded; a request that
  is cancelled while thinking keeps only the user's message.
- QML receives the controller as the context property `Conversations`, next to `Assistant` and `Devices`.
- The database location comes from `QStandardPaths.AppDataLocation`; tests pass `:memory:` so they never touch real data.

## History

`core/history.py` (`HistoryController`, exposed to QML as `History`) is a second view over the same store. It keeps its own
search query, groups entries by day (`Today`, `Yesterday`, weekday, then dates) and supports a select mode.

- Search and select-all apply to what is currently visible; selections that a new search hides are dropped, so a
  bulk delete never touches rows the user cannot see.
- All deletes go through `ConversationsController.removeMany` / `clearAll`, so the open conversation and the
  Conversations screen stay consistent; the history list refreshes from the controller's `listChanged` signal.
- Clicking a row opens it on the Conversations screen (`HistoryScreen.openConversation` → `Conversations.open`).

## Settings

```
QML Settings screen ──▶ SettingsController (QML: Settings) ──▶ SettingsStore (settings.json, validated, atomic writes)
                              │  changed(key)                     SecretStore ──▶ OS credential manager (keyring)
                              ▼
                  nina.app.apply_setting ──▶ AssistantController / LevelMeter / ConversationsController
```

- `core/settings.py`: one schema of keys, defaults and validators. Unknown keys are dropped, invalid values fall back
  to defaults individually, writes are atomic (temp file + replace), and a file that cannot be parsed is kept as
  `settings.json.bak`. `get()` returns copies, so changes only happen through `set()`.
- `core/settings_controller.py`: exposes `values` to QML and a `changed(key)` signal. QML reads
  `Settings.values["voice.speechRate"]` and writes with `Settings.set(key, value)`, which validates again in Python.
- Live effects: microphone choice (`LevelMeter`), speak-replies, speaking speed (`SpeechSynthesizer.set_rate`),
  start muted (applied once at startup), reduce motion and keyboard hints (Home). The speaker choice and the AI
  fields are stored for the speech provider and the model gateway; the demo services ignore them for now.
- History retention is applied at startup only. Deleting is irreversible, so changing the setting never deletes on
  its own, and the conversation that is open is always kept.
- API keys: `platform/security/secret_store` defines `SecretStore`; `KeyringSecretStore` accepts only OS-backed
  backends and rejects `fail`, `null` and plaintext ones, so it reports itself unavailable instead of weakening
  storage. Settings keep `ai.keys = {provider: {ref, hint}}` only. Errors never include the secret.
- The provider and routing-profile lists are read from `config/ai_gateway/` (`core/provider_catalog.py`), so no
  vendor is hard-coded in the UI; a small vendor-neutral fallback is used if those files are missing.

## Onboarding

- Shown while `general.onboardingDone` is false (the default). `Main.qml` hides the sidebar and loads
  `OnboardingScreen` in place of the current page; the title bar and window controls stay. Finishing or skipping sets
  the flag, and Settings > General > "Show again" clears it.
- Steps: Welcome, Microphone, AI, Ready. Choices use the same `Settings.set(...)` calls as the Settings screen, so
  nothing is stored twice; every step can be skipped.
- The microphone step uses `audio/mictest.py` (`MicTest`, exposed as `MicTest`), a wrapper around `LevelMeter` for the
  chosen device. `LevelMeter` falls back to a simulated signal when no input exists, so `MicTest.live` says whether
  real samples are being measured. The level bar stays empty and a notice is shown when they are not, so the screen
  never suggests a missing microphone is working. The test stops when the step is left or the screen closes.
- The Space shortcut is disabled during onboarding so it cannot start listening behind the screen.

## Plugging in real services

Implement the abstract classes in `nina/core/interfaces.py` (`SpeechRecognizer`, `AIProvider`, `SpeechSynthesizer`)
and pass them to `AssistantController` in `nina.app.build_controller`. The UI does not change. No vendor is
hard-coded anywhere.

## Visualization

`RibbonField.qml` is a Canvas implementation of the Lumen Ribbons. State presets (shape, amplitude, hue mix) are
blended continuously, so state changes are smooth morphs. Audio level scales amplitude.
Known limits of v1: Canvas strokes are CPU/GPU heavier than a shader and have no blur. The planned upgrade is a single
`ShaderEffect` fragment shader (compiled with `pyside6-qsb`) fed with the same uniforms (time, level, preset blend).
Lower `segments` or `fps`, or enable `reduceMotion`, on weak hardware.

## Notes

- Backend objects are exposed as QML context properties `Assistant` and `Devices`. Registering Python types as QML
  singletons breaks `QtQuick.Shapes` in current PySide6, so it is deliberately avoided.
- The engine is created before the backend objects and deleted first on exit to avoid binding errors at shutdown.
- `PySide6` (not only `PySide6-Essentials`) is required because Qt Multimedia ships in the add-ons package.
- The window is frameless. Drag, resize and window controls are implemented in QML; verify native snap behavior on Windows.
- Microphone permission handling (`QMicrophonePermission`) is not yet implemented and is needed for macOS.

## Next steps

1. Export / import of conversations.
2. Real speech and AI providers behind the interfaces (use `Settings`, `SecretStore` and the gateway), including a
   "Test connection" button on the AI tab.
3. Speaker selection once a speech provider can use it.
4. Shader-based ribbons.
