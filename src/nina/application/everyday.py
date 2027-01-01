"""Shared voice/chat command review and private desktop results."""

import sys
import threading
from datetime import datetime

from PySide6.QtCore import Property, QObject, QTimer, Signal, Slot
from PySide6.QtGui import QGuiApplication, QImage

from nina.integrations import briefing, everyday, pilot
from nina.integrations.speech.speaker_filter import SpeakerFilter
from nina.sps.layers.cognitive.modules.intent_interpretation.everyday import parse
from nina.sps.layers.execution.modules.action_dispatch.everyday import dispatch
from nina.sps.layers.governance.modules.approval_gates.everyday import Review

HELP = """Try PC health, find file invoice, read clipboard, volume 40, brightness 60,
next song, morning briefing, web search Qt, latest news, weather in Sargodha,
check Gmail, check calendar, read screen explain this error, camera what is this,
learn my voice, forget my voice, watch for open palm, pilot windows.
Use pilot inspect TITLE then pilot point TITLE | BUTTON."""
PILOT = {
    "discover", "scroll",
    "maximize",
    "minimize",
    "restore",
    "windows",
    "focus",
    "inspect",
    "click",
    "tab",
    "page",
    "point",
}
GOOGLE = set(briefing.SCOPES) | {"disconnect"}
NETWORK = GOOGLE | {"web", "weather", "news"}


def ports():
    table = {
        "health": lambda *_: everyday.health(),
        "find": lambda _, arg, stop: everyday.find_files(arg, stop),
    }
    for key in PILOT:
        table[key] = pilot.pilot
    for key in GOOGLE:
        table[key] = briefing.google
    for key in NETWORK - GOOGLE:
        table[key] = lambda kind, arg, _: briefing.lookup(kind, arg)
    for key in ("camera", "palm"):
        table[key] = lambda kind, _, stop: everyday.camera(kind == "palm", stop)
    for key in (*everyday.MEDIA, "volume", "brightness"):
        table[key] = lambda kind, arg, _: everyday.media(kind, arg)
    return table


class DesktopTools(QObject):
    changed = Signal()
    showPanel = Signal()
    finished = Signal(object, object, object)

    def __init__(self, controller, planner, vision, parent=None):
        super().__init__(parent)
        self.controller, self.planner, self.vision = controller, planner, vision
        self.review = Review()
        self.speaker = SpeakerFilter()
        self.current = None
        self.review_timer = QTimer(self, singleShot=True)
        self.review_timer.timeout.connect(self.expire)
        self.note = HELP
        self.working = False
        self.finished.connect(self.complete)
        vision.changed.connect(self.vision_update)
        planner.alertChanged.connect(self.notify)
        self.vision_active = False
        self.capture = QTimer(self, singleShot=True)
        self.capture.timeout.connect(self.snapshot)
        self.stop_event = threading.Event()

    @Property("QVariantMap", notify=changed)
    def view(self):
        return dict(
            helpVisible=self.note == HELP, note=self.note,
            pending=bool(self.review.pending), busy=self.working,
        )

    def notify(self):
        if not self.planner.alert:
            return
        for window in QGuiApplication.topLevelWindows():
            if window.title() == "Nina":
                window.alert(10000)
        if sys.platform == "win32":
            try:
                from winotify import Notification

                Notification(
                    app_id="Nina", title="Reminder", msg="Open Nina to review your task."
                ).show()
            except Exception:
                pass

    @Slot(str, result=str)
    def route(self, text):
        command = parse(text)
        if not command:
            return ""
        kind, arg = command
        if kind == "time":
            now = datetime.now().strftime("%H:%M")
            if not self.working:
                self.review.pending = None
                self.display(now)
            return now
        self.showPanel.emit()
        if self.working:
            return "Finish or stop the active desktop tool first."
        self.review.pending = None
        if kind in {"help", "float"}:
            self.note = HELP
        elif kind == "brief":
            tasks = [r["title"] for r in self.planner.tasks if not r.get("done")]
            self.note = (
                datetime.now().strftime("%A %d %B, %H:%M")
                + "\nToday's open tasks and backlog:\n"
                + ("\n".join(tasks[:10]) or "No open tasks.")
            )
        elif kind == "forget":
            self.review.stage(command)
            self.note = "Remove the session voice filter?"
        else:
            self.review.stage(command)
            where = "External service" if kind in NETWORK or kind == "Website" else "Local device"
            if kind in ("camera", "screen"):
                where = "One image to local Ollama"
            self.note = f"{where} · {kind}\n{arg}\nReview before running. Expires in 45 seconds."
            if kind in PILOT:
                self.note += "\nOne action only. Check target. Double Esc to stop."
            if kind == "palm":
                self.note += "\nCamera will monitor for up to 30 seconds."
        if self.review.pending:
            self.review_timer.start(45000)
        self.changed.emit()
        return "Review in Desktop tools." if self.review.pending else "Desktop tools opened."

    def expire(self):
        if self.review.pending:
            self.review.pending = None
            self.display("Review expired. Request again.")

    def display(self, text):
        self.working = False
        self.current = None
        self.note = text
        self.changed.emit()

    @Slot()
    def approve(self):
        if self.working:
            return
        try:
            command = self.review.consume()
            kind, arg = command
            if kind in {"Calculator", "Notepad", "Website"}:
                from nina.sps.layers.execution.modules.action_dispatch.desktop import execute, plan

                started = execute(plan(kind, arg))
                return self.display("Open request sent." if started else "Could not open target.")
            if kind == "clipboard":
                return self.display(QGuiApplication.clipboard().text()[:3000] or "No text.")
            if kind in {"enroll", "forget"}:
                self.speaker.reset(kind == "enroll")
                return self.display(
                    "Use the local microphone three times. Dismiss each notice, then check voice status."
                    if kind == "enroll"
                    else "Filter cleared."
                )
            if (
                kind in {"camera", "screen"}
                and self.vision.settings.values["ai.providerId"] != "ollama"
            ):
                return self.display("Choose local Ollama first.")
            self.current = command if kind in {"camera", "screen"} else None
            self.stop_event = stop = threading.Event()
            self.working = True
            self.note = "Running " + kind + "…"
            if kind == "screen":
                self.note = "Switch to the primary screen content within 3 seconds."
                self.capture.start(3000)
            else:
                threading.Thread(target=self.run, args=(command, stop), daemon=True).start()
            self.changed.emit()
        except ValueError as error:
            self.display(str(error))

    def run(self, command, stop):
        try:
            result = dispatch(command, ports(), stop)
        except ImportError:
            result = "Install Nina's everyday extras and restart."
        except Exception as exc:
            if command[0] in PILOT:
                result = ("Target unavailable or changed. No automatic retry. "
                          "Try pilot windows, pilot discover WORD or active window describe controls.")
            else:
                result = f"{command[0]} unavailable ({type(exc).__name__}). Check settings."
        if not stop.is_set() or stop is self.stop_event:
            try:
                self.finished.emit(stop, command, result)
            except RuntimeError:
                pass

    @Slot(object, object, object)
    def complete(self, stop, command, result):
        if stop is not self.stop_event:
            return
        if stop.is_set():
            return self.display("Stopped. Check any action already dispatched.")
        if isinstance(result, bytes):
            self.analyze(QImage.fromData(result))
        elif isinstance(result, bool):
            if result:
                self.controller.stopSpeaking()
            self.display("Palm detected." if result else "No palm detected.")
        else:
            self.display(result)

    def snapshot(self):
        screen = QGuiApplication.primaryScreen()
        if screen:
            self.analyze(screen.grabWindow(0).toImage())
        else:
            self.display("No primary screen.")

    def analyze(self, image):
        from nina.sps.layers.knowledge.modules.snapshot_management.vision import preview_image

        try:
            self.vision.clear()
            self.vision.image = preview_image(image)
            self.vision_active = True
            self.vision.analyze(self.current[1])
        except ValueError as error:
            self.vision_active = False
            self.display(str(error))

    def vision_update(self):
        if self.vision_active and not self.vision.busy:
            self.vision_active = False
            result = self.vision.output
            self.vision.image = ""
            self.display(result or "Vision cancelled.")

    @Slot()
    def stop(self):
        self.stop_event.set()
        self.stop_event = threading.Event()
        self.review.pending = None
        self.review_timer.stop()
        self.capture.stop()
        self.vision_active = False
        self.vision.clear()
        self.controller.stopSpeaking()
        self.display("Stopped. Already submitted operations may finish.")
