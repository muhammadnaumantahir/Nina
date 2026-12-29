from PySide6.QtCore import QUrl

from nina.core.settings import SettingsStore
from nina.core.settings_controller import SettingsController
from nina.platform.security.secret_store import InMemorySecretStore


def test_add_route_export_and_remove(tmp_path):
    settings = SettingsController(
        SettingsStore(tmp_path / "settings.json"), InMemorySecretStore(), str(tmp_path)
    )
    hub = settings.hub
    assert hub.routes() == []
    assert hub.addKey("groq", "gsk_test_secret", "mine")
    assert hub.routes() and {pid for pid, _ in hub.routes()} == {"groq"}
    assert "gsk_test_secret" not in (tmp_path / "model_hub.json").read_text()
    hub.exportKeys(QUrl.fromLocalFile(str(tmp_path / "keys.json")))
    hub.removeKey("groq")
    assert hub.routes() == []
    hub.importKeys(QUrl.fromLocalFile(str(tmp_path / "keys.json")))
    assert hub.routes()
