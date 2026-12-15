# Nina: SPS component foundation

Keep `L1`–`L10` and the current package names. Advance the manifest, not the folder depth:
`SPS layer component → named sub-component → smaller package or implementation only when useful`.
Keep the Brain, Gateway, and desktop outside this hierarchy. The thesis demonstration must use a
real assistant task, not a multiplication example.

## This slice

1. Add manifest tests: component keys and sub-components agree with the checked-in packages,
   nesting is explicit where present, and architecture IDs remain compatible.
2. Extend the manifest with immutable component metadata and canonical snake_case keys. Document
   ownership and migration rules. Do not add empty packages.
3. Use fixture source to test deterministic, non-executing local Python code graph indexing.
   Report module/symbol ownership and distinguish in-package dependency edges from external imports.
4. Expose the graph as JSON through `python -m nina.sps code-graph`, and the architecture through
   `python -m nina.sps components`. Test both entry points, then run the complete existing suite.

## Next milestones (not part of this slice)

Local model gateway and real conversation; desktop graph and evidence views; a versioned skill
registry with policy and verification gates; then a bounded real-assistant capability experiment.

## Local gateway terminal smoke path

- Define a minimal text-chat provider contract and local-only gateway; keep vendor bindings out of
  SPS. Add a loopback-only Ollama adapter for model listing and a single text turn.
- Verify request payloads, malformed responses, missing server behavior, and refusal to follow a
  redirect. Provide terminal entry points that never require credentials or send to cloud.
- Leave desktop voice/provider settings and model downloads for their own tested integration.
