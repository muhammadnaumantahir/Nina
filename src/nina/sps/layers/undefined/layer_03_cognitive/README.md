# L3 — Cognitive

**Canonical responsibility:** reasoning, intent interpretation, planning and Brain integration.

Owned modules:
- `intent_interpretation` — understand the user's goal and constraints.
- `reasoning` — structure evidence and derive a response or decision.
- `task_planning` — decompose goals into ordered, dependency-aware tasks.
- `brain_integration` — connect the SPS cognitive flow to Nina's external Brain boundary.

The Brain implementation is a separate Nina subsystem under `src/nina/brain/`; it is not an eleventh SPS layer and is not owned by L3.
