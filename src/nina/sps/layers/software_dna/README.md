# L1 — Software DNA

**Canonical responsibility:** contracts, invariants, capability shape and system identity.

Owned modules:
- `system_identity` — product/system identity and versioned identity metadata.
- `invariants` — architecture and runtime invariants that must always hold.
- `capability_model` — canonical capability descriptors, lifecycle and metadata.
- `capability_registry` — authoritative registration, lookup and version ownership.
- `module_discovery` — discovery and loading metadata for approved modules.

This layer defines what the system and its capabilities are. It does not execute capabilities or make governance approvals.
