"""Canonical manifest for Nina's ten-layer SPS architecture."""

from dataclasses import dataclass


SPS_ARCHITECTURE_VERSION = "1.0.0"


@dataclass(frozen=True, slots=True)
class LayerDefinition:
    """Stable identity and responsibility of one canonical SPS layer."""

    layer_id: str
    name: str
    responsibility: str


SPS_LAYERS: tuple[LayerDefinition, ...] = (
    LayerDefinition("L1", "Software DNA", "Contracts, invariants, capability shape and system identity."),
    LayerDefinition("L2", "Governance", "Risk, authorization, policy, approval and rollback gates."),
    LayerDefinition("L3", "Cognitive", "Reasoning, intent interpretation, planning and Brain integration."),
    LayerDefinition("L4", "Knowledge", "Project facts, code context, snapshots and validation knowledge."),
    LayerDefinition("L5", "Experience", "Execution outcomes, disagreements, traces and feedback evidence."),
    LayerDefinition("L6", "Meta-Learning", "Capability evaluation, strategy selection and learning from evidence."),
    LayerDefinition("L7", "Adaptation", "Environment-specific adaptation and controlled behavioral adjustment."),
    LayerDefinition("L8", "Evolution", "Growth decisions, capability evolution and governed self-programming."),
    LayerDefinition("L9", "Verification", "Validation, testing, sandbox checks and evidence quality."),
    LayerDefinition("L10", "Execution", "Authorized actions, execution adapters and final delivery."),
)


def get_layer(layer_id: str) -> LayerDefinition:
    """Return a canonical layer by ID (case-insensitive), or raise KeyError."""
    normalized_id = layer_id.strip().upper()
    for layer in SPS_LAYERS:
        if layer.layer_id == normalized_id:
            return layer
    raise KeyError(f"Unknown SPS layer: {layer_id!r}")


__all__ = [
    "LayerDefinition",
    "SPS_ARCHITECTURE_VERSION",
    "SPS_LAYERS",
    "get_layer",
]
