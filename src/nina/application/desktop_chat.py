"""Bind explicit model routes to the Qt assistant without blocking the event loop."""

from nina.core.demo import DemoProvider
from nina.core.interfaces import AIProvider

from .model_selection import desktop_chat_reply, desktop_chat_request
from .model_transport import JsonTransport


class DesktopChatProvider(AIProvider):
    def __init__(self, settings, parent=None):
        super().__init__(parent)
        self._settings = settings
        self._turn_provider = ""
        self._prior = []
        self._transport = JsonTransport(self)
        self._demo = DemoProvider(self)
        self._transport.done.connect(self._on_response)
        self._transport.failed.connect(self.failed)
        self._demo.reply.connect(self.reply)

    def set_context(self, messages):
        self._prior = messages

    def request(self, text: str) -> None:
        self.cancel()
        if not self._settings.values["ai.providerId"]:
            self._demo.request(text)
            return
        if len(text) > 16000:
            self.failed.emit("Please keep the message under 16,000 characters.")
            return
        try:
            route = desktop_chat_request(
                self._settings, [*self._prior, {"role": "user", "content": text}]
            )
        except ValueError as error:
            self.failed.emit(str(error))
            return
        self._turn_provider = route.provider
        self._transport.request(route.url, route.headers, route.payload)

    def _on_response(self, body):
        try:
            result = desktop_chat_reply(self._turn_provider, body)
        except ValueError as error:
            self.failed.emit(str(error))
        else:
            self.reply.emit(result)

    def cancel(self) -> None:
        self._transport.cancel()
        self._demo.cancel()
