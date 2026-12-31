"""Optional Windows system tray and one explicitly registered shortcut."""

import ctypes
import sys
from ctypes import wintypes

from PySide6.QtCore import QAbstractNativeEventFilter
from PySide6.QtWidgets import QMenu, QStyle, QSystemTrayIcon


class Tray(QAbstractNativeEventFilter):
    def __init__(self, app, window, tools):
        super().__init__()
        self.app, self.window, self.tools = app, window, tools
        self.registered = False
        self.icon = QSystemTrayIcon(app.style().standardIcon(QStyle.SP_ComputerIcon), app)
        self.menu = QMenu()
        self.menu.addAction("Show Nina", self.open)
        self.menu.addAction("Desktop tools", self.panel)
        self.menu.addAction("Stop tools", tools.stop)
        self.menu.addSeparator()
        self.menu.addAction("Quit Nina", app.quit)
        self.icon.setContextMenu(self.menu)
        self.icon.setToolTip("Nina")
        self.icon.activated.connect(self.activate)
        if QSystemTrayIcon.isSystemTrayAvailable():
            self.icon.show()
            window.setProperty("trayReady", True)
        app.installNativeEventFilter(self)
        tools.optionsChanged.connect(self.sync)
        self.sync()

    def open(self):
        self.window.showNormal()
        self.window.raise_()
        self.window.requestActivate()

    def panel(self):
        if self.window.property("onboarding"):
            return self.open()
        self.tools.showPanel.emit()

    def activate(self, reason):
        if reason == QSystemTrayIcon.Trigger:
            self.open()

    def sync(self):
        if sys.platform != "win32":
            return
        user = ctypes.windll.user32
        if self.tools.flags["hotkey"] and not self.registered:
            self.registered = bool(user.RegisterHotKey(None, 0x4E49, 0x4003, ord("N")))
            if not self.registered:
                self.icon.showMessage("Nina", "Ctrl+Alt+N is already in use.")
        elif not self.tools.flags["hotkey"] and self.registered:
            user.UnregisterHotKey(None, 0x4E49)
            self.registered = False

    def nativeEventFilter(self, event_type, message):
        if self.registered and bytes(event_type).startswith(b"windows_"):
            msg = wintypes.MSG.from_address(int(message))
            if msg.message == 0x312 and msg.wParam == 0x4E49:
                self.panel()
                return True, 0
        return False, 0

    def shutdown(self):
        self.app.removeNativeEventFilter(self)
        if self.registered:
            ctypes.windll.user32.UnregisterHotKey(None, 0x4E49)
        self.icon.hide()
