# L2 — Governance

**Canonical responsibility:** risk, authorization, policy, approval and rollback gates.

Owned modules:
- `policy_management` — policy definitions, evaluation and policy versioning.
- `risk_assessment` — action/capability risk classification and risk evidence.
- `authorization` — authorization decisions and permission checks.
- `approval_gates` — explicit user or policy approval checkpoints.
- `rollback_controls` — rollback eligibility, checkpoints and recovery rules.

This layer decides what is permitted and under which conditions. It does not perform the approved action.
