import pytest

from nina.application.desktop_chat import DesktopChatProvider, conversation_prompt
from nina.core.settings import SettingsStore
from nina.core.settings_controller import SettingsController
from nina.platform.security.secret_store import InMemorySecretStore
from nina.sps.layers.software_dna.modules.system_identity import IDENTITY


@pytest.mark.parametrize("provider_id", ["", "google_gemini", "cloud_auto", "freellmapi"])
def test_identity_questions_do_not_need_a_model_or_cloud_consent(qapp, provider_id):
    settings = SettingsController(SettingsStore(), InMemorySecretStore())
    settings.set("ai.providerId", provider_id)
    chat = DesktopChatProvider(settings)
    answers = []
    chat.reply.connect(answers.append)
    chat.request("Who are you?")
    chat.request("Nina ko kis ne banaya?")
    chat.request_voice("What is your brain?")
    assert len(answers) == 3
    assert IDENTITY.name in answers[0]
    assert IDENTITY.creator in answers[1]
    assert answers[2] == IDENTITY.architecture
    assert IDENTITY.creator in conversation_prompt(settings.values)["content"]


def test_settings_exposes_the_sps_dna_and_memory_catalogs(qapp):
    from nina.sps.architecture import SPS_LAYERS

    settings = SettingsController(SettingsStore(), InMemorySecretStore())
    dna_layer = next(layer for layer in SPS_LAYERS if layer.key == "software_dna")
    assert {row["component_id"] for row in settings.dnaComponents} == {
        component.key for component in dna_layer.subcomponents
    }
    memory = {row["type_id"]: row["storage"] for row in settings.memoryTypes}
    assert memory == {
        "working": "Active chat context",
        "semantic": "Local settings",
        "preferences": "Local settings",
        "episodic": "Local conversation database",
        "project": "Project files and derived index",
        "experience": "SPS research event database",
    }
