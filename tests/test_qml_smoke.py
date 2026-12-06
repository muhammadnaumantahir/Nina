"""Loads the real QML UI offscreen and drives the voice flow end to end."""
import pytest
from PySide6.QtCore import QtMsgType, qInstallMessageHandler

import nina.app as app_mod
from nina.core.controller import AssistantController
from nina.core.conversations import ConversationsController
from nina.core.demo import DemoProvider, DemoRecognizer, DemoSynthesizer
from nina.core.store import ConversationStore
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
        engine = app_mod.create_engine(qapp, ctl, conv)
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
        # same teardown order as nina.app.main(): engine first, backend objects after
        import shiboken6

        shiboken6.delete(engine)
    finally:
        qInstallMessageHandler(old)
    assert problems == [], problems
