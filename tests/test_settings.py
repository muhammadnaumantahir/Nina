import json

import pytest

from nina.core.conversations import ConversationsController
from nina.core.settings import SettingsStore, defaults
from nina.core.settings_controller import SettingsController
from nina.core.store import ConversationStore
from nina.core.provider_catalog import FALLBACK_PROVIDERS, load_profiles, load_providers
from nina.platform.security.secret_store import InMemorySecretStore, SecretStoreUnavailable, mask
from nina.platform.security.secret_store.backends.system_keyring import KeyringSecretStore
from nina.app import apply_setting, wire_settings
from tests.test_controller import wait_for


# ---------------------------------------------------------------- store
def test_defaults_when_no_file(tmp_path):
    s = SettingsStore(tmp_path / "s.json")
    assert s.all() == defaults()
    assert s.get("voice.speakReplies") is True and s.get("ai.allowRemoteFallback") is False


def test_values_persist_and_reload(tmp_path):
    path = tmp_path / "sub" / "s.json"
    s = SettingsStore(path)
    assert s.set("voice.speechRate", 1.25) and s.set("general.reduceMotion", True)
    s2 = SettingsStore(path)
    assert s2.get("voice.speechRate") == 1.25 and s2.get("general.reduceMotion") is True


@pytest.mark.parametrize("key,bad", [
    ("voice.speakReplies", "yes"), ("voice.speechRate", "fast"), ("voice.speechRate", True),
    ("general.historyRetentionDays", 45), ("ai.baseUrl", "ftp://x"), ("ai.baseUrl", "http://a b"),
    ("ai.model", 5), ("nope.unknown", 1),
])
def test_invalid_values_rejected_and_unchanged(tmp_path, key, bad):
    s = SettingsStore(tmp_path / "s.json")
    before = s.all()
    assert s.set(key, bad) is False
    assert s.all() == before


def test_speech_rate_is_clamped(tmp_path):
    s = SettingsStore(tmp_path / "s.json")
    s.set("voice.speechRate", 9)
    assert s.get("voice.speechRate") == 2.0
    s.set("voice.speechRate", 0.01)
    assert s.get("voice.speechRate") == 0.5


def test_valid_urls_and_blank_accepted(tmp_path):
    s = SettingsStore(tmp_path / "s.json")
    assert s.set("ai.baseUrl", "http://localhost:11434") and s.set("ai.baseUrl", "")


def test_corrupt_file_is_set_aside_and_defaults_used(tmp_path):
    path = tmp_path / "s.json"
    path.write_text("{ not json", encoding="utf-8")
    s = SettingsStore(path)
    assert s.recovered and s.all() == defaults()
    assert (tmp_path / "s.json.bak").exists() and not path.exists()


def test_bad_or_unknown_entries_in_file_fall_back_individually(tmp_path):
    path = tmp_path / "s.json"
    path.write_text(json.dumps({"voice.speechRate": 1.5, "general.historyRetentionDays": 45, "junk": 1}))
    s = SettingsStore(path)
    assert s.get("voice.speechRate") == 1.5 and s.get("general.historyRetentionDays") == 0
    assert "junk" not in s.all()


def test_no_temp_files_left_behind(tmp_path):
    s = SettingsStore(tmp_path / "s.json")
    s.set("voice.muteOnStart", True)
    assert [p.name for p in tmp_path.iterdir()] == ["s.json"]


# ---------------------------------------------------------- secret store
def test_mask_never_reveals_short_secrets():
    assert mask("abcd") == "••••"
    assert mask("sk-abcdefghijkl1234") == "••••1234"


def test_keyring_store_rejects_insecure_backends():
    from keyring.backends.fail import Keyring as FailKeyring

    store = KeyringSecretStore(backend=FailKeyring())
    assert store.available is False
    with pytest.raises(SecretStoreUnavailable):
        store.set("ref", "secret")


def test_keyring_store_rejects_plaintext_backend_by_name():
    class PlaintextKeyring:
        pass

    assert KeyringSecretStore(backend=PlaintextKeyring()).available is False


def test_keyring_store_uses_a_secure_backend_and_hides_errors():
    class Fake:
        data = {}

        def set_password(self, svc, ref, secret):
            self.data[(svc, ref)] = secret

        def get_password(self, svc, ref):
            return self.data.get((svc, ref))

        def delete_password(self, svc, ref):
            self.data.pop((svc, ref))

    store = KeyringSecretStore(backend=Fake())
    assert store.available
    store.set("r", "s3cret")
    assert store.get("r") == "s3cret"
    store.delete("r")
    assert store.get("r") is None

    class Boom(Fake):
        def set_password(self, *a):
            raise OSError("locked: s3cret")

    with pytest.raises(SecretStoreUnavailable) as e:
        KeyringSecretStore(backend=Boom()).set("r", "s3cret")
    assert "s3cret" not in str(e.value)


# -------------------------------------------------------------- catalog
def test_catalog_falls_back_when_files_missing(tmp_path):
    assert load_providers(tmp_path) == FALLBACK_PROVIDERS
    assert [p["profile_id"] for p in load_profiles(tmp_path)] == ["local_first", "balanced", "cloud_first"]


def test_catalog_reads_gateway_config():
    ids = [p["provider_id"] for p in load_providers()]
    assert "ollama" in ids and len(ids) >= 3
    assert [p["profile_id"] for p in load_profiles()] == ["local_first", "balanced", "cloud_first"]


# ----------------------------------------------------------- controller
@pytest.fixture
def ctl(qapp, tmp_path):
    return SettingsController(SettingsStore(tmp_path / "s.json"), InMemorySecretStore(), str(tmp_path))


def test_set_emits_changed_only_for_real_changes(ctl):
    seen = []
    ctl.changed.connect(seen.append)
    assert ctl.set("voice.speechRate", 1.5) is True
    assert ctl.set("voice.speechRate", 1.5) is True  # same value: accepted, no event
    assert ctl.set("voice.speechRate", "fast") is False
    assert seen == ["voice.speechRate"]
    assert ctl.values["voice.speechRate"] == 1.5


def test_api_key_goes_to_secret_store_not_to_settings(qapp, tmp_path):
    secrets = InMemorySecretStore()
    path = tmp_path / "s.json"
    c = SettingsController(SettingsStore(path), secrets, str(tmp_path))
    c.set("ai.providerId", "ollama")
    assert c.saveApiKey("  sk-abcdefghijkl1234  ") is True
    assert c.hasApiKey and c.keyHint == "••••1234"
    assert secrets.get("nina/ai/ollama") == "sk-abcdefghijkl1234"
    assert "abcdefghijkl" not in path.read_text()  # only a reference and a hint are on disk
    assert "nina/ai/ollama" in path.read_text()


def test_key_state_follows_the_selected_provider(ctl):
    ctl.set("ai.providerId", "ollama")
    ctl.saveApiKey("sk-abcdefghijkl1234")
    ctl.set("ai.providerId", "custom_openai_compatible")
    assert not ctl.hasApiKey
    ctl.set("ai.providerId", "ollama")
    assert ctl.hasApiKey


def test_clear_key_removes_secret_and_reference(qapp, tmp_path):
    secrets = InMemorySecretStore()
    c = SettingsController(SettingsStore(tmp_path / "s.json"), secrets, "")
    c.set("ai.providerId", "ollama")
    c.saveApiKey("sk-abcdefghijkl1234")
    c.clearApiKey()
    assert not c.hasApiKey and secrets.get("nina/ai/ollama") is None


def test_save_key_fails_closed_without_secure_storage(qapp, tmp_path):
    secrets = InMemorySecretStore(available=False)
    path = tmp_path / "s.json"
    c = SettingsController(SettingsStore(path), secrets, "")
    c.set("ai.providerId", "ollama")
    assert c.secureStorageAvailable is False
    assert c.saveApiKey("sk-abcdefghijkl1234") is False
    assert c.keyError and not c.hasApiKey
    assert "abcdefghijkl" not in path.read_text()


def test_save_key_needs_provider_and_value(ctl):
    assert ctl.saveApiKey("x") is False and ctl.keyError == "Choose a provider first."
    ctl.set("ai.providerId", "ollama")
    assert ctl.saveApiKey("   ") is False


# ------------------------------------------------- settings take effect
def make_parts(qapp, tmp_path, **seed):
    from nina.core.controller import AssistantController
    from nina.core.demo import DemoProvider, DemoRecognizer, DemoSynthesizer

    store = SettingsStore(tmp_path / "s.json")
    for k, v in seed.items():
        store.set(k.replace("__", "."), v)
    settings = SettingsController(store, InMemorySecretStore(), "")
    conv = ConversationsController(ConversationStore(":memory:"))
    tts = DemoSynthesizer(word_ms=10)
    c = AssistantController(DemoRecognizer(word_ms=10), DemoProvider(delay_ms=20), tts, init_delay_ms=10, recorder=conv)
    wire_settings(settings, c, conv)
    return settings, c, conv, tts


def test_speak_replies_off_keeps_assistant_quiet(qapp, tmp_path):
    settings, c, conv, _ = make_parts(qapp, tmp_path)
    settings.set("voice.speakReplies", False)
    c.start()
    assert wait_for(lambda: c.state == "idle")
    c.submitText("hello")
    assert wait_for(lambda: conv.messageCount == 2)
    assert c.state != "speaking" and wait_for(lambda: c.state == "idle")


def test_speak_replies_on_still_speaks(qapp, tmp_path):
    settings, c, conv, _ = make_parts(qapp, tmp_path)
    c.start()
    assert wait_for(lambda: c.state == "idle")
    c.submitText("hello")
    assert wait_for(lambda: c.state == "speaking")


def test_speech_rate_changes_synthesizer_speed(qapp, tmp_path):
    settings, _, _, tts = make_parts(qapp, tmp_path)
    settings.set("voice.speechRate", 2.0)
    assert tts._timer.interval() == 5
    settings.set("voice.speechRate", 0.5)
    assert tts._timer.interval() == 20


def test_start_muted_applies_at_startup(qapp, tmp_path):
    _, c, _, _ = make_parts(qapp, tmp_path, voice__muteOnStart=True)
    assert c.muted is True


def test_input_device_reaches_the_level_meter(qapp, tmp_path):
    from PySide6.QtCore import QObject, Signal

    class Meter(QObject):
        level = Signal(float)
        device = None

        def set_device_id(self, d):
            self.device = d

    from nina.core.controller import AssistantController
    from nina.core.demo import DemoProvider, DemoRecognizer, DemoSynthesizer

    meter = Meter()
    c = AssistantController(DemoRecognizer(), DemoProvider(), DemoSynthesizer(), level_meter=meter)
    settings = SettingsController(SettingsStore(tmp_path / "s.json"), InMemorySecretStore(), "")
    wire_settings(settings, c, ConversationsController(ConversationStore(":memory:")))
    settings.set("voice.inputDevice", "mic-7")
    assert meter.device == "mic-7"


def test_retention_purges_old_conversations_but_keeps_open_one(qapp, tmp_path):
    import time

    store = ConversationStore(":memory:")
    now = time.time()
    old = store.create_conversation(now=now - 40 * 86400)
    store.add_message(old, "user", "ancient", now=now - 40 * 86400)
    open_one = store.create_conversation(now=now - 90 * 86400)
    store.add_message(open_one, "user", "old but open", now=now - 90 * 86400)
    fresh = store.create_conversation(now=now - 86400)
    store.add_message(fresh, "user", "recent", now=now - 86400)
    conv = ConversationsController(store)
    conv.open(open_one)
    assert conv.applyRetention(0) == 0  # 0 keeps everything
    assert conv.applyRetention(30) == 1
    assert {r["id"] for r in store.list_conversations()} == {open_one, fresh}


def test_retention_runs_at_startup_not_when_changed(qapp, tmp_path):
    import time

    store = ConversationStore(":memory:")
    t = time.time() - 100 * 86400
    cid = store.create_conversation(now=t)
    store.add_message(cid, "user", "stale", now=t)
    from nina.core.controller import AssistantController
    from nina.core.demo import DemoProvider, DemoRecognizer, DemoSynthesizer

    conv = ConversationsController(store)
    c = AssistantController(DemoRecognizer(), DemoProvider(), DemoSynthesizer())
    settings = SettingsController(SettingsStore(tmp_path / "s.json"), InMemorySecretStore(), "")
    wire_settings(settings, c, conv)
    assert conv.totalCount == 1  # default keeps everything
    settings.set("general.historyRetentionDays", 90)
    assert conv.totalCount == 1  # changing the setting deletes nothing immediately
    wire_settings(settings, c, conv)  # next start
    assert conv.totalCount == 0
