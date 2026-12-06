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

1. Export / import of conversations; retention setting.
2. Settings: Voice & Audio (device selection via `AudioDevices`), AI Configuration, General.
3. First-launch onboarding.
4. Real speech and AI providers behind the interfaces.
5. Shader-based ribbons.
