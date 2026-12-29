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
