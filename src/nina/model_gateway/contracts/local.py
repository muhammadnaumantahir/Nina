"""Provider-neutral contract for local, text-only inference."""

from typing import Protocol


class LocalModelError(RuntimeError):
    """A local model request could not be completed."""


class LocalTextProvider(Protocol):
    def list_models(self) -> tuple[str, ...]: ...

    def chat(self, model: str, prompt: str) -> str: ...
