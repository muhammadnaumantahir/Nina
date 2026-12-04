# L10 — Execution

**Canonical responsibility:** authorized actions, execution adapters and final delivery.

Owned modules:
- `action_dispatch` — dispatch an already-authorized action to its adapter.
- `execution_adapters` — stable interfaces to concrete execution mechanisms.
- `file_operations` — controlled file read/write/patch operations.
- `process_control` — controlled process lifecycle and command execution.
- `result_delivery` — return results and execution status to the caller.

This layer performs approved operations. It must not bypass Layer 2 authorization or Layer 9 verification requirements.
