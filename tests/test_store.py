from datetime import datetime, timedelta

import pytest

from nina.core.store import TITLE_MAX, ConversationStore, make_title
from nina.core.timefmt import format_when


@pytest.fixture
def store():
    s = ConversationStore(":memory:")
    yield s
    s.close()


def test_first_user_message_titles_conversation(store):
    cid = store.create_conversation()
    store.add_message(cid, "user", "Plan my week")
    store.add_message(cid, "user", "Second message does not rename")
    assert store.get_conversation(cid)["title"] == "Plan my week"


def test_assistant_message_does_not_set_title(store):
    cid = store.create_conversation()
    store.add_message(cid, "assistant", "Hello")
    assert store.get_conversation(cid)["title"] == ""


def test_long_title_is_shortened_to_one_line():
    t = make_title("word " * 40 + "\nnew line")
    assert len(t) <= TITLE_MAX and t.endswith("…") and "\n" not in t


def test_messages_keep_order_and_roles(store):
    cid = store.create_conversation()
    store.add_message(cid, "user", "a")
    store.add_message(cid, "assistant", "b")
    assert [(m["role"], m["text"]) for m in store.messages(cid)] == [("user", "a"), ("assistant", "b")]


def test_invalid_role_rejected(store):
    cid = store.create_conversation()
    with pytest.raises(ValueError):
        store.add_message(cid, "system", "x")


def test_list_is_newest_first_with_preview_and_count(store):
    a = store.create_conversation(now=1)
    store.add_message(a, "user", "old one", now=1)
    b = store.create_conversation(now=2)
    store.add_message(b, "user", "new one", now=2)
    store.add_message(b, "assistant", "latest reply", now=3)
    rows = store.list_conversations()
    assert [r["id"] for r in rows] == [b, a]
    assert rows[0]["preview"] == "latest reply" and rows[0]["message_count"] == 2


def test_new_message_moves_conversation_to_top(store):
    a = store.create_conversation(now=1)
    store.add_message(a, "user", "first", now=1)
    b = store.create_conversation(now=2)
    store.add_message(b, "user", "second", now=2)
    store.add_message(a, "assistant", "bump", now=5)
    assert store.list_conversations()[0]["id"] == a


def test_search_matches_title_and_message_text_case_insensitively(store):
    a = store.create_conversation()
    store.add_message(a, "user", "Budget review")
    store.add_message(a, "assistant", "Try the envelope method")
    b = store.create_conversation()
    store.add_message(b, "user", "Weekend trip")
    assert [r["id"] for r in store.list_conversations("budget")] == [a]
    assert [r["id"] for r in store.list_conversations("ENVELOPE")] == [a]
    assert store.list_conversations("nothing here") == []


def test_search_treats_wildcards_literally(store):
    a = store.create_conversation()
    store.add_message(a, "user", "100% done")
    b = store.create_conversation()
    store.add_message(b, "user", "plain text")
    assert [r["id"] for r in store.list_conversations("%")] == [a]
    assert [r["id"] for r in store.list_conversations("_")] == []


def test_rename_ignores_blank(store):
    cid = store.create_conversation("Old")
    assert store.rename(cid, "   ") is False
    assert store.rename(cid, "  New   name ") is True
    assert store.get_conversation(cid)["title"] == "New name"


def test_delete_cascades_to_messages(store):
    cid = store.create_conversation()
    store.add_message(cid, "user", "bye")
    assert store.delete(cid) is True
    assert store.messages(cid) == [] and store.get_conversation(cid) is None
    assert store.delete(cid) is False


def test_persists_across_reopen(tmp_path):
    path = tmp_path / "sub" / "c.db"
    s = ConversationStore(path)
    cid = s.create_conversation()
    s.add_message(cid, "user", "remember me")
    s.close()
    s2 = ConversationStore(path)
    assert s2.messages(cid)[0]["text"] == "remember me"
    s2.close()


def test_newer_schema_is_refused(tmp_path):
    path = tmp_path / "c.db"
    ConversationStore(path).close()
    import sqlite3

    db = sqlite3.connect(path)
    db.execute("PRAGMA user_version = 99")
    db.commit()
    db.close()
    with pytest.raises(RuntimeError):
        ConversationStore(path)


def test_format_when():
    now = datetime(2026, 12, 6, 15, 0)
    ts = lambda d: d.timestamp()
    assert format_when(ts(now.replace(hour=9, minute=5)), now) == "09:05"
    assert format_when(ts(now - timedelta(days=1)), now) == "Yesterday"
    assert format_when(ts(now - timedelta(days=3)), now) == (now - timedelta(days=3)).strftime("%A")
    assert format_when(ts(datetime(2026, 3, 4, 10)), now) == "Mar 4"
    assert format_when(ts(datetime(2025, 3, 4, 10)), now) == "Mar 4, 2025"
