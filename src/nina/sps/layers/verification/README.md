# L9 — Verification

**Canonical responsibility:** validation, testing, sandbox checks and evidence quality.

Owned modules:
- `validation` — validate outputs, contracts and invariants.
- `test_orchestration` — select and run relevant automated tests.
- `sandbox_validation` — validate candidates in an isolated, disposable environment.
- `evidence_quality` — assess whether verification evidence is sufficient and trustworthy.

A passing test suite is evidence, not proof of complete security. Execution permissions remain governed by Layer 2.
