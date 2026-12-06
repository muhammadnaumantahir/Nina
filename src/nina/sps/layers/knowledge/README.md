# L4 — Knowledge

**Canonical responsibility:** project facts, code context, snapshots and validation knowledge.

Owned modules:
- `project_knowledge` — structured facts about projects and the active workspace.
- `code_knowledge_graph` — code entities and their relationships.
  - `parsing` — source-file and declaration extraction.
  - `indexing` — incremental repository indexing.
  - `storage` — graph persistence and schema migrations.
  - `relationships` — imports, definitions, calls and dependency edges.
  - `queries` — graph traversal and contextual lookup.
- `context_retrieval` — rank and retrieve relevant knowledge for a task.
- `snapshot_management` — versioned context and project snapshots.
- `validation_knowledge` — known validation rules and previous verification findings.

**Code graph location:** this Layer 4 module is the single owner of Nina's repository/code knowledge graph. Do not create a duplicate top-level graph subsystem.
