# Architecture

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

1. Conversations screen with transcript persistence.
2. History with search.
3. Settings: Voice & Audio (device selection via `AudioDevices`), AI Configuration, General.
4. First-launch onboarding.
5. Real speech and AI providers behind the interfaces.
6. Shader-based ribbons.
