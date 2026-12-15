"""Explicit local-only route; remote fallback is not available here."""

from ..contracts import LocalModelError, LocalTextProvider


class LocalModelGateway:
    def __init__(self, provider: LocalTextProvider):
        self._provider = provider

    def models(self) -> tuple[str, ...]:
        return self._provider.list_models()

    def chat(self, model: str, prompt: str) -> str:
        if not model.strip() or not prompt.strip():
            raise LocalModelError("Choose a local model and enter a non-empty message.")
        return self._provider.chat(model.strip(), prompt)
