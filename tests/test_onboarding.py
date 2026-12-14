import pytest
from PySide6.QtCore import QObject, Signal

from nina.audio.mictest import MicTest
from nina.core.settings import SettingsStore
from nina.core.settings_controller import SettingsController
from nina.platform.security.secret_store import InMemorySecretStore


class FakeMeter(QObject):
    level = Signal(float)

    def __init__(self, live=True):
        super().__init__()
        self.live = live
        self.device = None
        self.started = self.stopped = 0

    def set_device_id(self, d):
        self.device = d

    def start(self):
        self.started += 1

    def stop(self):
        self.stopped += 1


@pytest.fixture
def settings(qapp, tmp_path):
    return SettingsController(SettingsStore(tmp_path / "s.json"), InMemorySecretStore(), "")


def test_onboarding_is_pending_by_default_and_remembered(qapp, tmp_path):
    path = tmp_path / "s.json"
    s = SettingsController(SettingsStore(path), InMemorySecretStore(), "")
    assert s.values["general.onboardingDone"] is False
    assert s.set("general.onboardingDone", True)
    again = SettingsController(SettingsStore(path), InMemorySecretStore(), "")
    assert again.values["general.onboardingDone"] is True
    again.set("general.onboardingDone", False)  # "Show again" in Settings
    assert SettingsStore(path).get("general.onboardingDone") is False


def test_mic_test_reports_level_only_while_running(qapp, settings):
    meter = FakeMeter()
    t = MicTest(settings, meter)
    meter.level.emit(0.8)
    assert t.level == 0.0 and not t.running
    t.start()
    assert t.running and t.live and meter.started == 1
    meter.level.emit(0.6)
    assert t.level == pytest.approx(0.6)
    t.stop()
    assert not t.running and t.level == 0.0 and meter.stopped == 1


def test_mic_test_uses_the_chosen_device(qapp, settings):
    meter = FakeMeter()
    t = MicTest(settings, meter)
    settings.set("voice.inputDevice", "usb-mic")
    t.start()
    assert meter.device == "usb-mic"


def test_mic_test_is_not_live_without_a_real_microphone(qapp, settings):
    t = MicTest(settings, FakeMeter(live=False))
    t.start()
    assert t.running and not t.live  # the UI must not pretend a simulated signal is the microphone


def test_stop_without_start_is_harmless(qapp, settings):
    meter = FakeMeter()
    MicTest(settings, meter).stop()
    assert meter.stopped == 0


def test_real_level_meter_is_simulated_without_input_device(qapp):
    from nina.audio.level import LevelMeter

    m = LevelMeter()
    assert m.live is False  # not started yet
    m.stop()
