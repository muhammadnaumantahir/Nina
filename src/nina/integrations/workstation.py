"""Local workstation inventory and narrowly reviewed, reversible maintenance."""

import os
import shutil
import sys
import time
from pathlib import Path


def diagnostics(kind, arg, stop):
    import psutil

    if kind == "disk":
        rows = []
        for device in psutil.disk_partitions():
            if "remote" in device.opts or "cdrom" in device.opts:
                continue
            try:
                disk = psutil.disk_usage(device.mountpoint)
                rows.append(
                    f"{device.mountpoint}  {disk.percent}% used · {disk.free / 2**30:.1f} GiB free"
                )
            except OSError:
                continue
        return "\n".join(rows) or "No readable volumes."
    if kind == "developer":
        tools = ("git", "python", "flutter", "dart", "docker", "ollama", "node", "wsl")
        rows = [
            f"{tool} · {'installed' if shutil.which(tool) else 'not on PATH'}" for tool in tools
        ]
        try:
            listening = {
                c.laddr.port for c in psutil.net_connections(kind="tcp") if c.status == "LISTEN"
            }
            for port, name in [
                (11434, "Ollama"),
                (3001, "FreeLLMAPI"),
                (5678, "n8n"),
                (4317, "RumiReach"),
                (47831, "RumiPlay"),
            ]:
                rows.append(
                    f"{name} · port {port} {'listening' if port in listening else 'inactive'}"
                )
        except (OSError, psutil.Error):
            rows.append("Cannot inspect listeners.")
        return "\n".join(rows)
    running = []
    for proc in psutil.process_iter(["name", "memory_info"]):
        if stop.is_set():
            return "Stopped."
        if proc.info["memory_info"]:
            running.append((proc.info["memory_info"].rss, proc.info["name"] or "?"))
    cpu = psutil.cpu_percent(0.3)
    ram = psutil.virtual_memory().percent
    return "\n".join(
        [
            f"CPU {cpu}% · RAM {ram}%",
            "High memory pressure. Review unused apps."
            if ram > 85
            else "No high RAM pressure detected.",
            "High CPU use. Check again after active jobs finish."
            if cpu > 85
            else "CPU below 85% in this sample.",
            "Largest resident sets",
            *[
                f"{name} · {size / 2**20:.0f} MiB"
                for size, name in sorted(running, reverse=True)[:8]
            ],
        ]
    )


def active_window():
    if sys.platform != "win32":
        raise ValueError("Active window capture needs Windows.")
    import win32gui
    import win32process

    handle = win32gui.GetForegroundWindow()
    pid = win32process.GetWindowThreadProcessId(handle)[1]
    if not handle or pid == os.getpid():
        raise ValueError("Switch to another application first.")
    return handle, pid


def foreground_name():
    import psutil

    return psutil.Process(active_window()[1]).name()


def startup_entries():
    import winreg

    key = r"Software\Microsoft\Windows\CurrentVersion\Run"
    rows = []
    for hive, scope in [
        (winreg.HKEY_CURRENT_USER, "User"),
        (winreg.HKEY_LOCAL_MACHINE, "Computer"),
    ]:
        try:
            with winreg.OpenKey(hive, key) as handle:
                for i in range(winreg.QueryInfoKey(handle)[1]):
                    rows.append(scope + " · " + winreg.EnumValue(handle, i)[0])
        except OSError:
            continue
    return "\n".join(rows) or "No Run entries found."


def set_login(enabled):
    import winreg

    path = Path(__file__).resolve().parents[3] / "Start-Nina.cmd"
    if not path.is_file():
        raise ValueError("Launch from the Nina checkout.")
    with winreg.CreateKey(
        winreg.HKEY_CURRENT_USER, r"Software\Microsoft\Windows\CurrentVersion\Run"
    ) as k:
        if enabled:
            winreg.SetValueEx(k, "NinaDesktop", 0, winreg.REG_SZ, f'"{path}"')
        else:
            try:
                winreg.DeleteValue(k, "NinaDesktop")
            except FileNotFoundError:
                pass


def preview(folder):
    """Direct children only, stale temporary files, never traverse junctions."""
    root = Path(folder)
    if not root.is_dir() or root.is_symlink():
        return {}
    found = {}
    for f in root.iterdir():
        if len(found) >= 30:
            break
        try:
            stat = f.lstat()
            if (
                f.suffix.lower() == ".tmp"
                and not f.is_symlink()
                and f.is_file()
                and not getattr(stat, "st_file_attributes", 0) & 1024
                and stat.st_mtime < time.time() - 7 * 86400
            ):
                found[f] = (stat.st_ino, stat.st_mtime_ns, stat.st_size)
        except OSError:
            continue
    return found


def recycle(folder, reviewed, stop):
    from send2trash import send2trash

    if not reviewed or preview(folder) != reviewed:
        raise ValueError("Preview changed. Request cleanup again.")
    count = 0
    for path, identity in reviewed.items():
        if stop.is_set():
            break
        if preview(folder).get(path) != identity:
            continue
        try:
            send2trash(str(path))
            count += 1
        except OSError:
            continue
    return f"Recycled {count} of {len(reviewed)} reviewed files."
