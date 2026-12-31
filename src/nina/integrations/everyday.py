"""Device adapters. Optional packages load only on explicit use."""

import os
import sys
import time
from pathlib import Path

MEDIA = {
    "volume_up": 175,
    "volume_down": 174,
    "mute": 173,
    "play": 179,
    "next": 176,
    "previous": 177,
}


def health():
    import psutil

    try:
        battery = psutil.sensors_battery()
    except (OSError, AttributeError):
        battery = None
    disk = psutil.disk_usage(str(Path.home()))
    return (
        f"CPU {psutil.cpu_percent(interval=0.15)}% · RAM {psutil.virtual_memory().percent}% · "
        f"Disk free {disk.free / 2**30:.1f} GiB · "
        + (f"Battery {battery.percent:.0f}%" if battery else "No battery reported")
    )


def find_files(query, stop):
    found = []
    deadline = time.monotonic() + 4
    for name in ("Documents", "Desktop", "Downloads"):
        root = Path.home() / name
        if root.is_symlink() or getattr(root, "is_junction", lambda: False)():
            continue
        for base, dirs, files in os.walk(root):
            dirs[:] = [
                d
                for d in dirs
                if not d.startswith(".")
                and not getattr(Path(base, d), "is_junction", lambda: False)()
            ]
            if stop.is_set() or time.monotonic() > deadline:
                return "\n".join([*found, "Search stopped early."])
            for item in files:
                if query.casefold() in item.casefold():
                    found.append(str(Path(base, item)))
                    if len(found) >= 20:
                        return "\n".join(found)
    return "\n".join(found) or "No matching files in Documents, Desktop or Downloads."


def media(kind, value):
    if sys.platform != "win32":
        raise ValueError("Windows is required for device controls.")
    if kind == "brightness":
        import screen_brightness_control as sbc

        sbc.set_brightness(int(value), display=0)
        return f"Display 1 brightness {sbc.get_brightness(display=0)[0]}%"
    if kind == "volume":
        import comtypes
        from pycaw.pycaw import AudioUtilities

        comtypes.CoInitialize()
        try:
            device = AudioUtilities.GetSpeakers().EndpointVolume
            device.SetMasterVolumeLevelScalar(int(value) / 100, None)
            return f"Volume {round(device.GetMasterVolumeLevelScalar() * 100)}%"
        finally:
            comtypes.CoUninitialize()
    import ctypes

    key = MEDIA[kind]
    for flags in (0, 2):
        ctypes.windll.user32.keybd_event(key, 0, flags, 0)
    return f"Sent {kind.replace('_', ' ')} key."


def camera(palm, stop):
    import cv2

    detector = None
    if palm:
        import mediapipe as mp

        opts = mp.tasks.vision.GestureRecognizerOptions(
            base_options=mp.tasks.BaseOptions(model_asset_path=os.environ["NINA_GESTURE_MODEL"])
        )
        detector = mp.tasks.vision.GestureRecognizer.create_from_options(opts)
    cap = cv2.VideoCapture(0)
    try:
        deadline = time.monotonic() + 30
        while not stop.is_set() and time.monotonic() < deadline:
            ok, frame = cap.read()
            if not ok:
                raise ValueError("Cannot read camera.")
            if not detector:
                return cv2.imencode(".jpg", frame)[1].tobytes()
            image = mp.Image(
                image_format=mp.ImageFormat.SRGB, data=cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
            )
            gestures = detector.recognize(image).gestures
            if (
                gestures
                and gestures[0][0].category_name == "Open_Palm"
                and gestures[0][0].score >= 0.75
            ):
                return True
            time.sleep(0.08)
        return False
    finally:
        cap.release()
        if detector:
            detector.close()
