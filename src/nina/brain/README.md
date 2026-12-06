# Nina Brain Boundary

The Brain is Nina's replaceable reasoning/model boundary and is intentionally outside the SPS ten-layer count.

The Brain receives conversation/task context from Nina product modules, applies reasoning and uses `nina.model_gateway` to access configured local or cloud AI models. It must not import concrete vendor SDKs or read API keys directly.

The Brain does not own provider registration, model routing, credential storage or desktop UI.
