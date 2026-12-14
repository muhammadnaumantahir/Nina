"""Loads the real QML UI offscreen and drives the voice flow end to end."""
import pytest
from PySide6.QtCore import QtMsgType, qInstallMessageHandler, QObject, QMetaObject, Qt

import nina.app as app_mod
from nina.core.controller import AssistantController
from nina.core.conversations import ConversationsController
from nina.core.demo import DemoProvider, DemoRecognizer, DemoSynthesizer
from nina.core.settings import SettingsStore
from nina.core.settings_controller import SettingsController
from nina.core.store import ConversationStore
from nina.platform.security.secret_store import InMemorySecretStore
from tests.test_controller import wait_for


def test_ui_loads_and_runs_voice_flow(qapp):
    problems = []

    def handler(mode, ctx, msg):
        if mode in (QtMsgType.QtWarningMsg, QtMsgType.QtCriticalMsg, QtMsgType.QtFatalMsg):
            # ignore sandbox audio-backend noise
            if "pulse" in msg.lower() or "pipewire" in msg.lower() or "multimedia" in msg.lower():
                return
            problems.append(msg)

    old = qInstallMessageHandler(handler)
    try:
        app_mod.load_fonts()
        conv = ConversationsController(ConversationStore(":memory:"))
        ctl = AssistantController(
            DemoRecognizer(word_ms=10), DemoProvider(delay_ms=40), DemoSynthesizer(word_ms=5),
            init_delay_ms=10, recorder=conv,
        )
        settings = SettingsController(SettingsStore(None), InMemorySecretStore(available=False))
        settings.set("general.onboardingDone", True)  # the first-launch flow is exercised separately below
        engine = app_mod.create_engine(qapp, ctl, conv, settings)
        assert engine.rootObjects(), "Main.qml failed to load"
        win = engine.rootObjects()[0]
        assert wait_for(lambda: ctl.state == "idle")

        for step, expected in [(ctl.toggleMicrophone, "listening"), (ctl.stopAndSend, "thinking")]:
            step()
            assert ctl.state == expected
            wait_for(lambda: False, 120)  # let QML render a few frames
            assert not win.grabWindow().isNull()
        assert wait_for(lambda: ctl.state == "speaking")
        wait_for(lambda: False, 120)
        assert wait_for(lambda: ctl.state == "idle")
        assert conv.messageCount == 2  # the spoken exchange was saved

        # open the Conversations screen and render it with data, a search and a rename
        win.setProperty("page", "conversations")
        wait_for(lambda: False, 200)
        assert not win.grabWindow().isNull()
        conv.query = "week"
        conv.rename(conv.currentId, "Weekly plan")
        wait_for(lambda: False, 120)
        conv.query = "zzz-no-match"
        wait_for(lambda: False, 120)
        assert not win.grabWindow().isNull()
        conv.query = ""
        conv.newConversation()
        wait_for(lambda: False, 120)
        assert not win.grabWindow().isNull()

        # History: grouped list, select mode, search and the "nothing here" state
        hist = engine.rootContext().contextProperty("History")
        win.setProperty("page", "history")
        wait_for(lambda: False, 200)
        assert not win.grabWindow().isNull()
        hist.setSelectMode(True)
        hist.selectAll()
        wait_for(lambda: False, 120)
        assert not win.grabWindow().isNull()
        hist.setSelectMode(False)
        hist.query = "zzz-no-match"
        wait_for(lambda: False, 120)
        assert not win.grabWindow().isNull()
        hist.query = ""
        hist.deleteAll()
        wait_for(lambda: False, 120)
        assert not win.grabWindow().isNull()
        assert conv.totalCount == 0
        # Settings: every tab, a chosen provider (key section, unavailable secure storage), toggles
        win.setProperty("page", "settings")
        wait_for(lambda: False, 200)
        assert not win.grabWindow().isNull()
        settings.set("ai.providerId", "ollama")
        settings.saveApiKey("sk-abcdefghijkl1234")  # fails closed here: shows the warning banner
        settings.set("voice.speechRate", 1.4)
        settings.set("general.reduceMotion", True)
        settings.set("general.showShortcutHints", False)
        wait_for(lambda: False, 150)
        assert not win.grabWindow().isNull()
        win.setProperty("page", "home")
        wait_for(lambda: False, 150)
        assert not win.grabWindow().isNull()

        # First launch: welcome -> microphone (live test) -> AI -> ready -> finish
        settings.set("general.onboardingDone", False)
        wait_for(lambda: False, 250)
        loader = win.findChild(QObject, "pageLoader")
        screen = loader.property("item")
        assert screen is not None and screen.property("lastStep") == 3
        mic = engine.rootContext().contextProperty("MicTest")
        for step in range(4):
            screen.setProperty("step", step)
            if step == 1:
                mic.start()
                wait_for(lambda: False, 120)
                assert mic.running
            wait_for(lambda: False, 150)
            assert not win.grabWindow().isNull()
        assert not mic.running  # leaving the microphone step stops the test
        screen.setProperty("step", 3)
        QMetaObject.invokeMethod(screen, "finish", Qt.DirectConnection)
        wait_for(lambda: False, 200)
        assert settings.values["general.onboardingDone"] is True
        assert not win.grabWindow().isNull()

        # same teardown order as nina.app.main(): engine first, backend objects after
        import shiboken6

        shiboken6.delete(engine)
    finally:
        qInstallMessageHandler(old)
    assert problems == [], problems
