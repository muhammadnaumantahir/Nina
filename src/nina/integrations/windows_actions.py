"""Reviewed user desktop actions. Never interpret free-form shell commands."""

import os
import sys
from pathlib import Path


def applications():
    if sys.platform != "win32":
        return {}
    found = {}
    for key in ("APPDATA", "PROGRAMDATA"):
        base = Path(os.environ[key]) / "Microsoft/Windows/Start Menu/Programs"
        for path in base.rglob("*.lnk"):
            if not path.is_file() or path.is_symlink():
                continue
            found.setdefault(path.stem.casefold(), []).append(path)
    return found


def perform(kind, arg):
    if sys.platform != "win32":
        raise ValueError("Windows required.")
    if kind in {"apps", "launch"}:
        names = applications()
        if kind == "apps":
            return "\n".join(sorted(names)[:300]) or "No shortcuts found."
        matches = names.get(arg.casefold(), [])
        if len(matches) != 1:
            import difflib

            return "Use an exact, unique shortcut: " + ", ".join(
                difflib.get_close_matches(arg.casefold(), names, n=6, cutoff=0.35)
            )
        os.startfile(str(matches[0]))
        return "Launch requested: " + matches[0].stem
    if kind == "close_app":
        import win32gui
        import win32process

        wins = []

        def check(hwnd, _):
            if (
                win32gui.IsWindowVisible(hwnd)
                and win32gui.GetWindowText(hwnd) == arg
                and win32process.GetWindowThreadProcessId(hwnd)[1] != os.getpid()
            ):
                wins.append(hwnd)

        win32gui.EnumWindows(check, None)
        if len(wins) != 1 or win32gui.GetWindowText(wins[0]) != arg:
            raise ValueError("Use one exact visible window title.")
        win32gui.PostMessage(wins[0], 0x0010, 0, 0)
        return "Close requested. Check for a save dialog."
    import ctypes

    if kind == "lock":
        if not ctypes.windll.user32.LockWorkStation():
            raise OSError
    elif kind == "sleep":
        if not ctypes.windll.powrprof.SetSuspendState(False, False, False):
            raise OSError
    elif kind in {"shutdown", "restart"}:
        # Ask Windows for a normal, non-forced shutdown.
        import subprocess

        subprocess.run(
            [
                str(Path(os.environ["SystemRoot"]) / "System32/shutdown.exe"),
                "/s" if kind == "shutdown" else "/r",
                "/t",
                "0",
            ],
            check=True,
        )
    else:
        raise ValueError("Unsupported action.")
    return "Windows action requested."


def approved_path(value):
    raw = Path(value.strip())
    if not raw.is_absolute() or raw.is_symlink() or str(raw).startswith(("//", "\\\\", "\\\\?")):
        raise ValueError("Choose an absolute local path.")
    path = raw.resolve(strict=True)
    if not any(
        path.is_relative_to((Path.home() / d).resolve())
        for d in ("Desktop", "Downloads", "Documents")
    ):
        raise ValueError("Use Desktop, Downloads or Documents.")
    return path


def move_plan(arg):
    source, folder = map(approved_path, arg.split("|", 1))
    target = folder / source.name
    if not source.is_file() or not folder.is_dir() or target.exists() or target.is_symlink():
        raise ValueError("Select an existing file and a destination without a conflict.")
    stat = source.stat()
    return source, target, stat.st_ino, stat.st_size, stat.st_mtime_ns


def move(arg, approved):
    if move_plan(arg) != approved:
        raise ValueError("File changed. Review again.")
    source, target = approved[:2]
    if os.name == "nt":
        os.rename(source, target)
    else:
        os.link(source, target)
        source.unlink()
    return f"Moved to {target}"
