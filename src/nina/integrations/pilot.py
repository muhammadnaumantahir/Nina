"""One reviewed Windows UIA target per operation. No generated commands."""

import os
import sys
import threading
import time


def unique(items, label):
    matches = [
        item for item in items if item.window_text().strip().casefold() == label.strip().casefold()
    ]
    if len(matches) != 1:
        raise ValueError("Expected exactly one matching title or control. Inspect again.")
    return matches[0]


def move(start, end, position, place, stop):
    previous = start
    for step in range(1, 21):
        if stop.is_set() or position() != previous:
            raise ValueError("Cursor movement cancelled.")
        previous = tuple(round(a + (b - a) * step / 20) for a, b in zip(start, end, strict=True))
        place(*previous)
        time.sleep(0.025)
    if stop.is_set() or position() != end:
        raise ValueError("Pointer moved. Cancelled.")


def watch(stop, done, user):
    last = 0
    held = False
    while not done.wait(0.025):
        down = bool(user.GetAsyncKeyState(27) & 0x8000)
        if down and not held:
            now = time.monotonic()
            if now - last < 0.7:
                stop.set()
                return
            last = now
        held = down


def pilot(kind, arg, stop):
    if sys.platform != "win32":
        raise ValueError("Pilot requires Windows.")
    import ctypes

    import comtypes

    comtypes.CoInitialize()
    done = threading.Event()
    try:
        import psutil
        import win32api
        import win32gui
        from pywinauto import Desktop

        threading.Thread(target=watch, args=(stop, done, ctypes.windll.user32), daemon=True).start()
        desk = Desktop(backend="uia")
        wins = [
            w for w in desk.windows() if w.process_id() != os.getpid() and w.window_text().strip()
        ]
        if kind == "windows":
            return "\n".join(w.window_text() for w in wins)[:4000] or "No windows."
        if kind=="discover":
            results=[]
            for window in wins[:20]:
                if stop.is_set():
                    return "Stopped."
                try:
                    for child in window.descendants():
                        if stop.is_set():
                            return "Stopped."
                        if child.element_info.control_type not in {"Button","Hyperlink","TabItem","MenuItem","CheckBox"}:
                            continue
                        name=child.window_text().strip()
                        if arg.casefold() in name.casefold() and child.is_visible():
                            results.append(f"{window.window_text()} | {name}")
                            if len(results)==15:
                                return "\n".join(results)
                except Exception:
                    continue
            return "\n".join(results) or "No matches. Try active window describe the toolbar."
        title, label = arg, ""
        if kind in {"tab", "click", "point","scroll"}:
            title, separator, label = arg.rpartition("|")
            if not separator or not label.strip():
                raise ValueError("Enter window title | control name.")
        win = unique(wins, title)
        if kind in ("tab", "page","scroll") and psutil.Process(win.process_id()).name().lower() not in {
            "chrome.exe",
            "msedge.exe",
            "firefox.exe",
            "brave.exe",
        }:
            raise ValueError("Select a supported browser window.")
        if kind in ("page", "inspect"):
            out = []
            for item in win.descendants():
                if stop.is_set():
                    return "Stopped."
                role = item.element_info.control_type
                if role in ("Button", "TabItem", "Hyperlink", "MenuItem", "CheckBox") or (
                    kind == "page" and role == "Text"
                ):
                    name = item.window_text().strip()
                    if name and item.is_visible():
                        out.append(role + " · " + name[:200])
                    if len(out) >= 80:
                        break
            return "\n".join(out)[:5000] or "No accessible items."
        if stop.is_set():
            return "Stopped."
        if kind in {"maximize", "minimize", "restore"}:
            if win.window_text().strip() != title.strip() or stop.is_set():
                raise ValueError("Window changed or stopped.")
            getattr(win, kind)()
            time.sleep(0.15)
            verified = {
                "maximize": win.is_maximized,
                "minimize": win.is_minimized,
                "restore": lambda: not win.is_maximized() and not win.is_minimized(),
            }[kind]()
            return f"{kind} verified." if verified else "Window state unverified."
        win.set_focus()

        def focused():
            return (
                win32gui.GetForegroundWindow() == win.handle
                and win.window_text().strip() == title.strip()
            )

        if not focused() or stop.is_set():
            raise ValueError("Window changed or cancelled.")
        if kind=="scroll":
            direction=label.strip().lower()
            if direction not in {"up","down"}:
                raise ValueError("Use TITLE | up or TITLE | down.")
            docs=[d for d in win.descendants(control_type="Document") if d.is_visible()]
            if len(docs)!=1 or not focused() or stop.is_set():
                raise ValueError("Choose a browser with one visible document.")
            control=docs[0].iface_scroll
            before=control.CurrentVerticalScrollPercent
            if not focused() or stop.is_set():
                return "Stopped."
            control.Scroll(2,3 if direction=="down" else 0)
            time.sleep(.2)
            return "Page scroll verified." if control.CurrentVerticalScrollPercent!=before else "Scroll unverified."
        if kind == "focus":
            return "Verified active window: " + title
        allowed = {
            "tab": {"TabItem"},
            "click": {"Button", "CheckBox", "Hyperlink"},
            "point": {"Button", "TabItem", "CheckBox", "Hyperlink", "MenuItem"},
        }[kind]

        def target():
            return unique(
                [
                    i
                    for i in win.descendants()
                    if i.element_info.control_type in allowed and i.is_enabled() and i.is_visible()
                ],
                label,
            )

        item = target()
        identity = item.element_info.runtime_id
        if not identity:
            raise ValueError("Missing control identity.")
        rect = item.rectangle()
        end = ((rect.left + rect.right) // 2, (rect.top + rect.bottom) // 2)
        move(
            win32api.GetCursorPos(),
            end,
            win32api.GetCursorPos,
            lambda x, y: win32api.SetCursorPos((x, y)),
            stop,
        )
        if kind == "point":
            return "Pointer position verified."
        updated = target()
        if (
            not focused()
            or updated.rectangle() != rect
            or stop.is_set()
            or win32api.GetCursorPos() != end
            or updated.element_info.runtime_id != identity
        ):
            raise ValueError("Target changed. Cancelled.")
        if kind == "tab":
            updated.iface_selection_item.Select()
            return (
                "Tab selected."
                if updated.iface_selection_item.CurrentIsSelected
                else "Tab selection unverified."
            )
        before = (
            updated.get_toggle_state() if updated.element_info.control_type == "CheckBox" else None
        )
        if stop.is_set():
            return "Stopped."
        if before is not None:
            updated.toggle()
            return (
                "Checkbox changed."
                if updated.get_toggle_state() != before
                else "Change unverified."
            )
        updated.invoke()
        time.sleep(0.2)
        if not focused():
            return "Active window or title changed. Inspect before continuing."
        return "Control invoked. Outcome unverified. Inspect before continuing."
    finally:
        done.set()
        comtypes.CoUninitialize()
