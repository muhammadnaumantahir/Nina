# ADR-0001: Nina Modular Architecture and SPS Boundaries

- **Status:** Accepted baseline
- **Date:** 2026-12-04

## Context

Nina is being restarted as a desktop-first, voice-first personal assistant. It must demonstrate a working voice interaction early while retaining a modular architecture that can grow into broader SPS capabilities.

## Decisions

1. Preserve the ten canonical SPS layer names and responsibilities from SPS-CA.
2. Treat each SPS layer as a top-level SPS module. Place layer-owned modules beneath that layer; allow submodules/components where useful.
3. Keep the Brain outside the ten-layer count as a replaceable reasoning/model boundary.
4. Keep cross-layer orchestration in the SPS runtime, not as an additional layer.
5. Keep Nina product capabilities such as voice assistant and conversation outside the SPS layer tree. They consume SPS contracts/runtime and can span multiple layers.
6. Keep desktop presentation, concrete provider integrations and shared platform services in independent packages.
7. Keep the code knowledge graph inside the Layer 4 Knowledge module `code_knowledge_graph`.
8. Use canonical layer names as folder names without numeric prefixes (for example, `knowledge/` and `software_dna/`). The stable L1-L10 ordering belongs in the SPS architecture manifest.
9. Add implementation incrementally. Scaffold folders do not represent completed functionality.

## Consequences

- Voice/UI can be developed and demonstrated before all SPS layers are fully implemented.
- Provider changes do not require changes to SPS architecture.
- New modules must have a clear owner and must not duplicate an existing layer responsibility.
- Tests are organized by package boundary and by integration path.
