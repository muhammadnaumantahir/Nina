"""The real-provider Home must present a usable text-only conversation."""

import shiboken6
from PySide6.QtCore import Property, QObject, Qt
from PySide6.QtTest import QTest

import nina.app as app
from nina.core.controller import AssistantController
from nina.core.conversations import ConversationsController
from nina.core.demo import DemoProvider, DemoRecognizer, DemoSynthesizer
from nina.core.settings import SettingsStore
from nina.core.settings_controller import SettingsController
from nina.core.store import ConversationStore
from nina.platform.security.secret_store import InMemorySecretStore
from tests.test_controller import wait_for


class TextOnlyController(AssistantController):
    @Property(bool, constant=True)
    def voicePreviewOnly(self):
        return True

    def setSpeakReplies(self, _value):
        super().setSpeakReplies(False)


def test_text_home_keeps_chat_and_reply_visible_at_minimum_window_size(qapp):
    conv = ConversationsController(ConversationStore(":memory:"))
    settings = SettingsController(SettingsStore(None), InMemorySecretStore())
    settings.set("general.onboardingDone", True)
    settings.set("ai.providerId", "ollama")
    controller = TextOnlyController(
        DemoRecognizer(),
        DemoProvider(delay_ms=25, text="Here is your local reply."),
        DemoSynthesizer(),
        init_delay_ms=5,
        recorder=conv,
    )
    engine = app.create_engine(qapp, controller, conv, settings)
    try:
        win = engine.rootObjects()[0]
        win.resize(960, 640)
        assert wait_for(lambda: controller.state == "idle")
        workspace = win.findChild(QObject, "homeTextWorkspace")
        assert workspace is not None and workspace.property("visible")
        transcript = win.findChild(QObject, "homeTextTranscript")
        composer = win.findChild(QObject, "homeTextComposer")
        assert transcript.property("height") > 100
        assert composer.property("enabled")
        QTest.keyClick(win, Qt.Key.Key_K, Qt.KeyboardModifier.ControlModifier)
        assert composer.property("activeFocus")
        assert composer.setProperty("text", "Hello Nina.")
        QTest.keyClick(win, Qt.Key.Key_Return, Qt.KeyboardModifier.ShiftModifier)
        assert controller.state == "idle"
        assert "\n" in composer.property("text")
        QTest.keyClick(win, Qt.Key.Key_Return)
        assert controller.state == "thinking"
        assert wait_for(lambda: controller.state == "idle")
        assert transcript.property("count") == 2
        assert composer.property("enabled")
        assert not win.grabWindow().isNull()
    finally:
        shiboken6.delete(engine)
