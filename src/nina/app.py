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


def build_settings(parent=None, path=None, secrets=None):
    from nina.core.settings import SettingsStore
    from nina.core.settings_controller import SettingsController
    from nina.platform.security.secret_store.backends.system_keyring import KeyringSecretStore

    folder = default_db_path().parent
    return SettingsController(
        SettingsStore(path or folder / "settings.json"),
        secrets or KeyringSecretStore(),
        data_folder=str(folder),
        parent=parent,
    )


def apply_setting(key: str, settings, controller, conversations, startup: bool = False) -> None:
    """Make one setting take effect. Called for every key at startup and again when it changes."""
    v = settings.values
    if key == "voice.inputDevice":
        controller.setInputDevice(v[key])
    elif key == "voice.language":
        controller.setSpeechLanguage(v[key])
    elif key in ("voice.neural", "voice.outputDevice"):
        controller.setVoiceOutput(v["voice.neural"], v["voice.outputDevice"])
    elif key == "voice.speakReplies":
        controller.setSpeakReplies(v[key])
    elif key == "voice.speechRate":
        controller.setSpeechRate(v[key])
    elif key == "general.historyRetentionDays":
        # Deleting is irreversible, so this runs only at startup (see wire_settings), never on a click.
        if startup:
            conversations.applyRetention(v[key])


def wire_settings(settings, controller, conversations) -> None:
    for key in ("voice.inputDevice", "voice.language", "voice.neural", "voice.speakReplies", "voice.speechRate", "general.historyRetentionDays"):
        apply_setting(key, settings, controller, conversations, startup=True)
    controller.setMuted(settings.values["voice.muteOnStart"])  # startup preference only
    settings.changed.connect(lambda key: apply_setting(key, settings, controller, conversations))


def build_controller(parent=None, conversations=None, settings=None):
    """Compose adapters at the desktop entry point, with an explicitly labelled demo mode."""
    from nina.application.desktop_chat import DesktopChatProvider
    from nina.audio.level import LevelMeter
    from nina.core.controller import AssistantController
    from nina.core.demo import DemoProvider, DemoRecognizer, DemoSynthesizer
    from nina.integrations.speech.local_desktop import (
        build_local_recognizer,
        build_local_synthesizer,
    )

    local_input = build_local_recognizer(
        parent, saved_model=settings.values["voice.whisperModel"] if settings else ""
    )
    local_output = build_local_synthesizer(parent)
    controller = AssistantController(
        local_input or DemoRecognizer(parent),
        DesktopChatProvider(settings, parent, conversations=conversations) if settings is not None else DemoProvider(parent),
        local_output or DemoSynthesizer(parent),
        level_meter=None if local_input is not None else LevelMeter(parent),
        recorder=conversations,
        parent=parent,
    )
    controller.set_voice_availability(
        real_input=local_input is not None, real_output=local_output is not None
    )
    if settings is not None:
        def apply_mode():
            controller.set_live_mode(bool(settings.values["ai.providerId"]))
            controller.set_auto_endpoint(settings.values["ai.providerId"] in ("ollama", "colibri"))

        apply_mode()
        def route_changed(key):
            if key in {"ai.urduModel", "ai.providerId", "ai.model", "ai.baseUrl", "ai.cloudApproved", "ai.keys",
                       "memory.enabled", "memory.historyRecall", "memory.notes", "ai.lowMemory", "ai.localBackup", "ai.localPreference"}:
                controller.reset_model_turn()
                apply_mode()

        settings.changed.connect(route_changed)
    return controller


def create_engine(app, controller=None, conversations=None, settings=None):
    from PySide6.QtCore import QUrl
    from PySide6.QtQml import QQmlApplicationEngine
    from PySide6.QtQuick import QQuickWindow  # noqa: F401  (typed root objects)

    from nina.application.attachment import Attachment
    from nina.application.evolution import Evolution
    from nina.application.model_tools import ModelTools
    from nina.application.planner import Planner
    from nina.application.project_evolution import ProjectEvolution
    from nina.application.research import Research
    from nina.application.research_dashboard import ResearchDashboard
    from nina.application.studio import Studio
    from nina.application.workspace import Workspace
    from nina.audio.devices import AudioDevices
    from nina.audio.mictest import MicTest
    from nina.core.history import HistoryController
    from nina.interfaces.desktop.views.code_graph import CodeGraphViewModel

    # The engine is created first and the backend objects after it, both as
    # children of the application. Qt deletes children in creation order, so
    # the QML items are torn down before the objects they bind to.
    engine = QQmlApplicationEngine(app)
    conversations = conversations or build_conversations(app)
    settings = settings or build_settings(app)
    controller = controller or build_controller(app, conversations, settings)
    devices = AudioDevices(app)
    wire_settings(settings, controller, conversations)
    ctx = engine.rootContext()
    from nina.integrations.speech.local_desktop import build_local_recognizer
    from nina.sps.layers.execution.modules.execution_adapters.voice.wake_session import WakeSession

    wake_input = build_local_recognizer(app, saved_model=settings.values["voice.whisperModel"])
    ctx.setContextProperty("Wake", WakeSession(controller, settings, wake_input, app))
    ctx.setContextProperty("Assistant", controller)
    ctx.setContextProperty("Conversations", conversations)
    ctx.setContextProperty("Attachment", Attachment(engine))
    ctx.setContextProperty("Settings", settings)
    ctx.setContextProperty("NinaCore", settings.nina_core)
    ctx.setContextProperty("ModelTools", ModelTools(settings, app))
    ctx.setContextProperty("Workspace", Workspace(settings, app))
    planner = Planner(settings.dataFolder, engine, settings=settings)
    ctx.setContextProperty("Planner", planner)
    from nina.application.assistant_tools import AssistantTools
    desktop = AssistantTools(controller, planner, Workspace(settings, engine), engine)
    engine.desktop = desktop
    ctx.setContextProperty("DesktopTools", desktop)
    from nina.application.desktop_chat import DesktopChatProvider
    if isinstance(getattr(controller, "_ai", None), DesktopChatProvider):
        controller._ai.desktop_tools = desktop
    for source in (getattr(controller, "_rec", None), wake_input):
        if source is not None:
            source.speaker_filter = desktop.speaker
    app.aboutToQuit.connect(desktop.stop)
    if planner.store is not None:
        settings.nina_core.attach_planner(planner)
    ctx.setContextProperty("Studio", Studio(engine))
    ctx.setContextProperty("Research", Research(settings, engine))
    ctx.setContextProperty("Evolution", Evolution(settings, engine))
    ctx.setContextProperty("ProjectEvolution", ProjectEvolution(settings, engine))
    code_graph = CodeGraphViewModel(PKG, app)
    ctx.setContextProperty("CodeGraph", code_graph)
    ctx.setContextProperty("SPSResearch", ResearchDashboard(settings.dataFolder, code_graph, engine))
    ctx.setContextProperty("History", HistoryController(conversations, app))
    ctx.setContextProperty("Devices", devices)
    ctx.setContextProperty("MicTest", MicTest(settings, parent=app))
    engine.addImportPath(str(QML_DIR))
    engine.load(QUrl.fromLocalFile(str(QML_DIR / "Main.qml")))
    return engine


def main(argv=None) -> int:
    os.environ.setdefault("QT_QUICK_CONTROLS_STYLE", "Basic")
    from PySide6.QtWidgets import QApplication

    app = QApplication(argv if argv is not None else sys.argv)
    app.setApplicationName("Nina")
    app.setOrganizationName("Nina")
    load_fonts()
    engine = create_engine(app)
    if not engine.rootObjects():
        return 1
    from nina.application.tray import Tray
    tray=Tray(app,engine.rootObjects()[0],engine.desktop)
    rc = app.exec()
    tray.shutdown()
    # Destroy the QML engine while the backend objects are still alive, so no
    # binding ever evaluates against a deleted object during shutdown.
    import shiboken6

    shiboken6.delete(engine)
    return rc
