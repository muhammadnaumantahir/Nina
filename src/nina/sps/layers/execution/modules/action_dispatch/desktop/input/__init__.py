"""Windows input for an explicitly selected visible window."""

import ctypes
import sys
from ctypes import wintypes
from dataclasses import dataclass


def windows():
    if sys.platform != "win32":
        return {}
    api = ctypes.windll.user32
    callback = ctypes.WINFUNCTYPE(wintypes.BOOL, wintypes.HWND, wintypes.LPARAM)
    found = {}

    @callback
    def visit(hwnd, _):
        title = ctypes.create_unicode_buffer(512)
        handle = wintypes.HWND(hwnd)
        pid = wintypes.DWORD()
        api.GetWindowThreadProcessId(handle, ctypes.byref(pid))
        if api.IsWindowVisible(handle) and api.GetWindowTextW(handle, title, 512):
            found[hwnd] = (pid.value, title.value)
        return True

    api.EnumWindows(visit, 0)
    return found


@dataclass(frozen=True)
class Input:
    kind: str
    hwnd: int
    identity: tuple
    x: int
    y: int

    @property
    def target(self):
        suffix = (
            f" at client coordinates ({self.x}, {self.y})"
            if self.kind in ("Move pointer", "Left click")
            else ""
        )
        return self.identity[1] + suffix

    def apply(self):
        if windows().get(self.hwnd) != self.identity:
            raise ValueError("Window changed. Refresh and review again.")
        api = ctypes.windll.user32
        api.GetForegroundWindow.restype = wintypes.HWND
        api.WindowFromPoint.restype = wintypes.HWND
        api.GetAncestor.restype = wintypes.HWND
        handle = wintypes.HWND(self.hwnd)
        api.SetForegroundWindow(handle)
        if api.GetForegroundWindow() != self.hwnd:
            raise ValueError("Could not focus the selected window.")
        if self.kind in ("Move pointer", "Left click"):
            rect = wintypes.RECT()
            point = wintypes.POINT(self.x, self.y)
            if not api.GetClientRect(handle, ctypes.byref(rect)) or not (
                0 <= self.x < rect.right and 0 <= self.y < rect.bottom
            ):
                raise ValueError("Point outside the selected window.")
            if not api.ClientToScreen(handle, ctypes.byref(point)):
                raise ValueError("Cannot locate point.")
            hit = api.WindowFromPoint(point)
            if not hit or api.GetAncestor(wintypes.HWND(hit), 2) != self.hwnd:
                raise ValueError("Point covered by another window.")
            if not api.SetCursorPos(point.x, point.y):
                raise ValueError("Cannot move pointer.")
            if self.kind == "Left click":
                actual = wintypes.POINT()
                if (
                    not api.GetCursorPos(ctypes.byref(actual))
                    or (actual.x, actual.y) != (point.x, point.y)
                    or api.WindowFromPoint(actual) != hit
                    or api.GetForegroundWindow() != self.hwnd
                ):
                    raise ValueError("Click target changed. Review again.")
                if any(api.GetAsyncKeyState(k) & 0x8000 for k in (16, 17, 18, 91, 92)):
                    raise ValueError("Release modifier keys first.")
                api.mouse_event(2, 0, 0, 0, 0)
                api.mouse_event(4, 0, 0, 0, 0)
        else:
            key = {"Page up": 33, "Page down": 34, "Home": 36, "End": 35}[self.kind]
            if any(api.GetAsyncKeyState(k) & 0x8000 for k in (16, 17, 18, 91, 92)):
                raise ValueError("Release modifier keys first.")
            if api.GetForegroundWindow() != self.hwnd:
                raise ValueError("Window focus changed.")
            api.keybd_event(key, 0, 1, 0)
            api.keybd_event(key, 0, 3, 0)
