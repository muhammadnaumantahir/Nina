"""Application entry point: wires services, controller and the QML UI."""
import os
import sys
from pathlib import Path

PKG = Path(__file__).resolve().parent
QML_DIR = PKG / "qml"
FONT_DIR = PKG / "assets" / "fonts"


def load_fonts() -> None:
    from PySide6.QtGui import QFontDatabase

    for f in sorted(FONT_DIR.glob("*.[ot]tf")):
        QFontDatabase.addApplicationFont(str(f))


def default_db_path() -> Path:
    """Per-user location of the conversation database."""
    from PySide6.QtCore import QStandardPaths

    base = QStandardPaths.writableLocation(QStandardPaths.AppDataLocation) or str(Path.home() / ".nina")
    return Path(base) / "conversations.db"


def build_conversations(parent=None, path=None):
    from nina.core.conversations import ConversationsController
    from nina.core.store import ConversationStore

    return ConversationsController(ConversationStore(path or default_db_path()), parent)


def build_controller(parent=None, conversations=None):
    """Compose the default (demo) services. Swap these for real providers later."""
    from nina.audio.level import LevelMeter
    from nina.core.controller import AssistantController
    from nina.core.demo import DemoProvider, DemoRecognizer, DemoSynthesizer

    return AssistantController(
        DemoRecognizer(parent),
        DemoProvider(parent),
        DemoSynthesizer(parent),
        level_meter=LevelMeter(parent),
        recorder=conversations,
        parent=parent,
    )


def create_engine(app, controller=None, conversations=None):
    from PySide6.QtCore import QUrl
    from PySide6.QtQml import QQmlApplicationEngine
    from PySide6.QtQuick import QQuickWindow  # noqa: F401  (typed root objects)

    from nina.audio.devices import AudioDevices
    from nina.core.history import HistoryController

    # The engine is created first and the backend objects after it, both as
    # children of the application. Qt deletes children in creation order, so
    # the QML items are torn down before the objects they bind to.
    engine = QQmlApplicationEngine(app)
    conversations = conversations or build_conversations(app)
    controller = controller or build_controller(app, conversations)
    devices = AudioDevices(app)
    ctx = engine.rootContext()
    ctx.setContextProperty("Assistant", controller)
    ctx.setContextProperty("Conversations", conversations)
    ctx.setContextProperty("History", HistoryController(conversations, app))
    ctx.setContextProperty("Devices", devices)
    engine.addImportPath(str(QML_DIR))
    engine.load(QUrl.fromLocalFile(str(QML_DIR / "Main.qml")))
    return engine


def main(argv=None) -> int:
    os.environ.setdefault("QT_QUICK_CONTROLS_STYLE", "Basic")
    from PySide6.QtGui import QGuiApplication

    app = QGuiApplication(argv if argv is not None else sys.argv)
    app.setApplicationName("Nina")
    app.setOrganizationName("Nina")
    load_fonts()
    engine = create_engine(app)
    if not engine.rootObjects():
        return 1
    rc = app.exec()
    # Destroy the QML engine while the backend objects are still alive, so no
    # binding ever evaluates against a deleted object during shutdown.
    import shiboken6

    shiboken6.delete(engine)
    return rc
