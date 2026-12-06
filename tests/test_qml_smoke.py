"""Loads the real QML UI offscreen and drives the voice flow end to end."""
import pytest
from PySide6.QtCore import QtMsgType, qInstallMessageHandler

import nina.app as app_mod
from nina.core.controller import AssistantController
from nina.core.demo import DemoProvider, DemoRecognizer, DemoSynthesizer
from test_controller import wait_for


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
        ctl = AssistantController(
            DemoRecognizer(word_ms=10), DemoProvider(delay_ms=40), DemoSynthesizer(word_ms=5), init_delay_ms=10
        )
        engine = app_mod.create_engine(qapp, ctl)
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
    finally:
        qInstallMessageHandler(old)
    assert problems == [], problems
