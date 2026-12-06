import pytest

from nina.core.conversations import ConversationsController
from nina.core.controller import AssistantController
from nina.core.demo import DemoProvider, DemoRecognizer, DemoSynthesizer
from nina.core.store import ConversationStore
from tests.test_controller import wait_for


@pytest.fixture
def conv(qapp):
    return ConversationsController(ConversationStore(":memory:"))


def test_record_creates_conversation_and_titles_it(conv):
    assert conv.currentId == -1 and conv.currentTitle == "New conversation"
    conv.record("user", "  Hello Nina ")
    conv.record("assistant", "Hi there")
    assert conv.currentId > 0
    assert conv.currentTitle == "Hello Nina"
    assert conv.messageCount == 2
    assert conv.conversations.rowCount() == 1 and conv.totalCount == 1


def test_blank_text_is_not_recorded(conv):
    conv.record("user", "   ")
    assert conv.currentId == -1 and conv.totalCount == 0


def test_new_conversation_detaches_then_starts_fresh(conv):
    conv.record("user", "first")
    first = conv.currentId
    conv.newConversation()
    assert conv.currentId == -1 and conv.messageCount == 0
    conv.record("user", "second")
    assert conv.currentId != first and conv.totalCount == 2


def test_open_loads_messages_and_continues_there(conv):
    conv.record("user", "alpha")
    a = conv.currentId
    conv.newConversation()
    conv.record("user", "beta")
    conv.open(a)
    assert conv.currentTitle == "alpha" and conv.messageCount == 1
    conv.record("assistant", "more")
    assert conv.messageCount == 2 and conv.currentId == a


def test_open_unknown_id_is_ignored(conv):
    conv.record("user", "x")
    cur = conv.currentId
    conv.open(9999)
    assert conv.currentId == cur


def test_search_filters_list_but_not_total(conv):
    conv.record("user", "budget plan")
    conv.newConversation()
    conv.record("user", "holiday ideas")
    conv.query = "budget"
    assert conv.visibleCount == 1 and conv.totalCount == 2
    conv.query = ""
    assert conv.visibleCount == 2


def test_rename_and_remove(conv):
    conv.record("user", "temp")
    cid = conv.currentId
    conv.rename(cid, "Renamed")
    assert conv.currentTitle == "Renamed"
    conv.remove(cid)
    assert conv.currentId == -1 and conv.totalCount == 0 and conv.messageCount == 0


def test_clear_all(conv):
    conv.record("user", "a")
    conv.newConversation()
    conv.record("user", "b")
    conv.clearAll()
    assert conv.totalCount == 0 and conv.currentId == -1


def test_assistant_flow_is_recorded(qapp, conv):
    c = AssistantController(
        DemoRecognizer(word_ms=10), DemoProvider(delay_ms=30), DemoSynthesizer(word_ms=5),
        init_delay_ms=10, recorder=conv,
    )
    c.start()
    assert wait_for(lambda: c.state == "idle")
    c.submitText("plan my week")
    assert wait_for(lambda: c.state == "idle" and conv.messageCount == 2)
    roles = [conv.messages.data(conv.messages.index(i, 0), conv.messages.RoleRole) for i in range(2)]
    assert roles == ["user", "assistant"]
    assert conv.currentTitle == "plan my week"


def test_cancelled_request_keeps_user_message_only(qapp, conv):
    c = AssistantController(
        DemoRecognizer(), DemoProvider(delay_ms=500), DemoSynthesizer(), init_delay_ms=10, recorder=conv
    )
    c.start()
    assert wait_for(lambda: c.state == "idle")
    c.submitText("never mind")
    c.cancel()
    assert conv.messageCount == 1


def test_recorder_failure_does_not_break_voice_flow(qapp):
    class Broken:
        def record(self, role, text):
            raise RuntimeError("disk full")

    c = AssistantController(
        DemoRecognizer(word_ms=10), DemoProvider(delay_ms=30), DemoSynthesizer(word_ms=5),
        init_delay_ms=10, recorder=Broken(),
    )
    c.start()
    assert wait_for(lambda: c.state == "idle")
    c.submitText("hello")
    assert wait_for(lambda: c.state == "speaking")
    assert wait_for(lambda: c.state == "idle")
