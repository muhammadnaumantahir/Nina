# Nina

A voice-first personal AI assistant for the desktop, built with **Python + PySide6 + Qt Quick/QML**.

This repository implements the UI/UX design specification ("NINA — Desktop Application UI/UX Design Specification").
Development is incremental; this first slice delivers the foundation and the Home experience.

![Home — idle](docs/screenshots/home-idle.png)

![Conversations](docs/screenshots/conversations.png)

## Status

| Area | State |
| --- | --- |
| Design tokens (`Theme`), icons, reusable components | Done |
| Frameless window, sidebar (collapses below 1280 px), title bar, status chips | Done |
| Home: idle, listening, thinking, speaking, error, initializing | Done |
| Signature **Lumen Ribbons** visualization (Canvas v1) | Done |
| Assistant state machine (`AssistantController`) | Done, unit-tested |
| Microphone level meter + device info (Qt Multimedia) | Done |
| Speech recognition, speech synthesis, AI provider | **Demo stubs** behind interfaces |
| **Conversations**: saved transcripts (SQLite), list, search, open and continue, rename, delete | Done, unit-tested |
| History, Settings (Voice & Audio, AI, General), Onboarding | Next steps (placeholders in navigation) |

Nothing here is wired to a real recognizer, voice or AI provider yet. The demo services simulate timing so the full
voice flow can be seen and tested. See [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md).

## Run

```bash
python -m venv .venv && source .venv/bin/activate   # Windows: .venv\Scripts\activate
pip install -e ".[dev]"
python -m nina          # or: nina
```

Keyboard: `Space` talk / send / interrupt · `Esc` cancel or stop · `Ctrl+K` focus the text input.

## Data

Conversations are stored in a local SQLite database (`conversations.db` in the per-user app data folder, e.g.
`%APPDATA%/Nina/Nina` on Windows). Everything is kept on the device. Deleting a conversation in the app removes it
from the database; `Conversations.clearAll()` removes all of them.

## Test

```bash
pytest          # state machine + offscreen QML smoke test (no display or audio device needed)
```

## Layout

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

## Licenses

Code: add your project license here. Bundled fonts Inter and DM Sans are under the SIL Open Font License
(see `src/nina/assets/fonts`).
