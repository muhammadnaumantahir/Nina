# ADR-0002: Desktop UI Stack

- **Status:** Accepted
- **Date:** 2026-12-04

## Context

Nina's first milestone is a polished, real-time voice assistant desktop application for demonstration. The project needs fluid animations and custom voice visualizations while keeping domain logic and SPS independent from the presentation layer.

## Decision

1. Nina V1 is a desktop application. A Web UI is not part of the first milestone.
2. Use PySide6 as the Python-to-Qt application framework.
3. Use Qt Quick/QML for the desktop presentation layer and animated UI components.
4. Use Qt Multimedia behind Nina-owned interfaces for microphone capture, audio playback and device management.
5. Keep QML presentation-only. Conversation orchestration, SPS, Brain and provider integrations remain in Python packages.
6. Validate packaging on Windows first during local development while avoiding Windows-specific dependencies in core packages.

## Consequences

- The desktop UI can deliver native device controls and rich animated presentation.
- Voice and AI services can be tested independently of QML.
- A future Web UI can be added as another client without replacing SPS, Brain or product modules.
- The first implementation must include a clear Python/QML boundary and asynchronous audio/AI handling.
