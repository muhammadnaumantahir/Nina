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
        # The 25 ms demo reply can finish during the simulated key release.
        states = []
        controller.stateChanged.connect(lambda: states.append(controller.state))
        QTest.keyClick(win, Qt.Key.Key_Return)
        assert "thinking" in states
        assert wait_for(lambda: controller.state == "idle")
        assert transcript.property("count") == 2
        assert composer.property("enabled")
        assert not win.grabWindow().isNull()
    finally:
        shiboken6.delete(engine)


def test_preview_routes_to_model_setup_and_keeps_unsent_draft(qapp):
    conv = ConversationsController(ConversationStore(":memory:"))
    settings = SettingsController(SettingsStore(None), InMemorySecretStore())
    settings.set("general.onboardingDone", True)
    controller = AssistantController(
        DemoRecognizer(), DemoProvider(delay_ms=10), DemoSynthesizer(),
        init_delay_ms=5, recorder=conv,
    )
    engine = app.create_engine(qapp, controller, conv, settings)
    try:
        win = engine.rootObjects()[0]
        win.resize(960, 640)
        assert wait_for(lambda: controller.state == "idle")
        composer = win.findChild(QObject, "homeTextComposer")
        assert composer.property("visible")
        composer.setProperty("text", "Keep this draft")
        route = win.findChild(QObject, "homeModelSetup")
        assert route.property("text") == "Set up AI"
        QTest.mouseClick(win, Qt.MouseButton.LeftButton,
                         pos=route.mapToScene(route.boundingRect().center()).toPoint())
        assert win.property("page") == "settings"
        screen = win.findChild(QObject, "pageLoader").property("item")
        assert screen.property("tab") == "ai"
        QTest.keyClick(win, Qt.Key.Key_K, Qt.KeyboardModifier.ControlModifier)
        composer = win.findChild(QObject, "homeTextComposer")
        assert composer.property("activeFocus")
        assert composer.property("text") == "Keep this draft"
        conv.record("user", "A separate conversation")
        assert composer.property("text") == ""  # never carry a draft into another chat
        composer.setProperty("text", "Another draft")
        QTest.keyClick(win, Qt.Key.Key_N, Qt.KeyboardModifier.ControlModifier)
        assert composer.property("text") == ""
        assert conv.currentId == -1
    finally:
        shiboken6.delete(engine)


def test_copy_response_from_home_without_formatting(qapp):
    conv = ConversationsController(ConversationStore(":memory:"))
    settings = SettingsController(SettingsStore(None), InMemorySecretStore())
    settings.set("general.onboardingDone", True)
    controller = AssistantController(
        DemoRecognizer(), DemoProvider(), DemoSynthesizer(),
        init_delay_ms=5, recorder=conv,
    )
    conv.record("user", "Show an HTML tag.")
    raw_reply = "<b>Literal tag</b>\nSecond line."
    conv.record("assistant", raw_reply)
    engine = app.create_engine(qapp, controller, conv, settings)
    try:
        win = engine.rootObjects()[0]
        transcript = win.findChild(QObject, "homeTextTranscript")
        assert transcript.property("visible")

        def copy_button():
            stack = [transcript.property("contentItem")]
            while stack:
                item = stack.pop()
                if item.objectName() == "copyMessage" and item.property("visible"):
                    return item
                stack.extend(item.childItems())
            return None
        assert wait_for(lambda: copy_button() is not None)
        button = copy_button()
        QTest.mouseClick(win, Qt.MouseButton.LeftButton,
                         pos=button.mapToScene(button.boundingRect().center()).toPoint())
        assert qapp.clipboard().text() == raw_reply
        assert button.property("text") == "Copied"
    finally:
        shiboken6.delete(engine)


def test_command_core_reacts_to_the_voice_controls_and_motion_setting(qapp):
    conv = ConversationsController(ConversationStore(":memory:"))
    settings = SettingsController(SettingsStore(None), InMemorySecretStore())
    settings.set("general.onboardingDone", True)
    settings.set("general.reduceMotion", True)
    controller = AssistantController(
        DemoRecognizer(word_ms=20), DemoProvider(delay_ms=160), DemoSynthesizer(word_ms=30),
        init_delay_ms=5, recorder=conv,
    )
    engine = app.create_engine(qapp, controller, conv, settings)
    try:
        win = engine.rootObjects()[0]
        win.resize(960, 640)
        assert wait_for(lambda: controller.state == "idle")
        core = win.findChild(QObject, "ninaCommandCore")
        indicator = win.findChild(QObject, "ninaCoreState")
        hit = win.findChild(QObject, "ninaCoreAction")
        assert core.property("visible") and core.property("reduceMotion")
        assert not core.property("motionRunning")
        assert hit.property("text") == "Try voice demo"
        assert indicator.property("text") == "Demo standby"

        def press(item):
            QTest.mouseClick(win, Qt.MouseButton.LeftButton,
                             pos=item.mapToScene(item.boundingRect().center()).toPoint())

        press(hit)
        assert controller.state == "listening"
        assert hit.property("text") == "Finish voice"
        assert indicator.property("text") == "Demo listening"
        assert not core.property("motionRunning")
        settings.set("general.reduceMotion", False)
        assert core.property("motionRunning")
        assert wait_for(lambda: bool(controller.partialText))
        press(hit)
        assert controller.state == "thinking"
        assert indicator.property("text") == "Thinking"
        assert wait_for(lambda: controller.state == "speaking")
        assert indicator.property("text") == "Demo speaking"
        QTest.keyClick(win, Qt.Key.Key_Escape)
        assert controller.state == "idle"
        assert not core.property("visible")
        assert conv.messageCount == 2
    finally:
        shiboken6.delete(engine)
