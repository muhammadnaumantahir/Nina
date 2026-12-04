# L5 — Experience

**Canonical responsibility:** execution outcomes, disagreements, traces and feedback evidence.

Owned modules:
- `execution_outcomes` — structured success, failure and partial-result records.
- `disagreement_records` — capture mismatches between expected and observed outcomes.
- `execution_traces` — append-only traces of relevant runtime decisions and actions.
- `feedback_evidence` — explicit user feedback and outcome-linked evidence.

Experience stores what happened and the supporting evidence. It does not independently authorize actions or create capabilities.
