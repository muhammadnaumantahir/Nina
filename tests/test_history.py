from datetime import datetime, timedelta

import pytest

from nina.core.conversations import ConversationsController
from nina.core.history import HistoryController, HistoryModel
from nina.core.store import ConversationStore
from nina.core.timefmt import format_day


def seeded(*items):
    """items: (title, days_ago) -> store with one user message per conversation."""
    store = ConversationStore(":memory:")
    now = datetime.now()
    ids = []
    for title, days_ago in items:
        ts = (now - timedelta(days=days_ago)).timestamp()
        cid = store.create_conversation(now=ts)
        store.add_message(cid, "user", title, now=ts)
        ids.append(cid)
    return store, ids


def role(model, row, r):
    return model.data(model.index(row, 0), r)


@pytest.fixture
def parts(qapp):
    store, ids = seeded(("Today chat", 0), ("Budget talk", 1), ("Old budget", 20), ("Trip ideas", 20))
    conv = ConversationsController(store)
    return conv, HistoryController(conv), ids


def test_format_day():
    now = datetime(2026, 12, 6, 15, 0)
    ts = lambda d: d.timestamp()
    assert format_day(ts(now), now) == "Today"
    assert format_day(ts(now - timedelta(days=1)), now) == "Yesterday"
    assert format_day(ts(now - timedelta(days=4)), now) == (now - timedelta(days=4)).strftime("%A")
    assert format_day(ts(datetime(2026, 3, 4, 9)), now) == "March 4"
    assert format_day(ts(datetime(2025, 3, 4, 9)), now) == "March 4, 2025"


def test_entries_newest_first_with_day_sections(parts):
    _, hist, _ = parts
    m = hist.entries
    assert m.rowCount() == 4 and hist.totalCount == 4
    assert [role(m, i, HistoryModel.SectionRole) for i in range(2)] == ["Today", "Yesterday"]
    # the two 20-day-old conversations share one section heading
    assert role(m, 2, HistoryModel.SectionRole) == role(m, 3, HistoryModel.SectionRole)
    assert role(m, 0, HistoryModel.TitleRole) == "Today chat"


def test_search_filters_but_keeps_total(parts):
    _, hist, _ = parts
    hist.query = "budget"
    assert hist.visibleCount == 2 and hist.totalCount == 4
    hist.query = "nothing like this"
    assert hist.visibleCount == 0 and hist.totalCount == 4


def test_select_mode_and_toggle(parts):
    _, hist, ids = parts
    hist.setSelectMode(True)
    assert hist.selectMode and hist.selectedCount == 0
    hist.toggleSelected(ids[0])
    hist.toggleSelected(ids[1])
    assert hist.selectedCount == 2
    hist.toggleSelected(ids[0])
    assert hist.selectedCount == 1
    sel = [role(hist.entries, i, HistoryModel.SelectedRole) for i in range(4)]
    assert sel.count(True) == 1


def test_leaving_select_mode_clears_selection(parts):
    _, hist, ids = parts
    hist.setSelectMode(True)
    hist.toggleSelected(ids[0])
    hist.setSelectMode(False)
    assert hist.selectedCount == 0 and not hist.selectMode


def test_select_all_respects_search_and_toggles_off(parts):
    _, hist, _ = parts
    hist.setSelectMode(True)
    hist.query = "budget"
    hist.selectAll()
    assert hist.selectedCount == 2 and hist.allSelected
    hist.selectAll()
    assert hist.selectedCount == 0 and not hist.allSelected


def test_selection_drops_entries_hidden_by_a_new_search(parts):
    _, hist, ids = parts
    hist.setSelectMode(True)
    hist.toggleSelected(ids[0])  # "Today chat"
    hist.query = "budget"
    assert hist.selectedCount == 0


def test_delete_selected_removes_only_those(parts):
    conv, hist, ids = parts
    hist.setSelectMode(True)
    hist.toggleSelected(ids[0])
    hist.toggleSelected(ids[2])
    hist.deleteSelected()
    assert hist.totalCount == 2 and conv.totalCount == 2
    assert not hist.selectMode and hist.selectedCount == 0
    titles = [role(hist.entries, i, HistoryModel.TitleRole) for i in range(2)]
    assert titles == ["Budget talk", "Trip ideas"]


def test_delete_selected_with_nothing_selected_is_a_noop(parts):
    _, hist, _ = parts
    hist.setSelectMode(True)
    hist.deleteSelected()
    assert hist.totalCount == 4


def test_deleting_the_open_conversation_detaches_it(parts):
    conv, hist, ids = parts
    conv.open(ids[1])
    assert conv.currentId == ids[1]
    hist.setSelectMode(True)
    hist.toggleSelected(ids[1])
    hist.deleteSelected()
    assert conv.currentId == -1 and conv.messageCount == 0


def test_delete_all(parts):
    conv, hist, _ = parts
    hist.deleteAll()
    assert hist.totalCount == 0 and hist.visibleCount == 0 and conv.totalCount == 0


def test_new_activity_appears_in_history(parts):
    conv, hist, _ = parts
    conv.newConversation()
    conv.record("user", "Fresh topic")
    assert hist.totalCount == 5
    assert role(hist.entries, 0, HistoryModel.TitleRole) == "Fresh topic"
    assert role(hist.entries, 0, HistoryModel.SectionRole) == "Today"


def test_remove_many_ignores_unknown_ids(qapp):
    store, ids = seeded(("a", 0), ("b", 0))
    conv = ConversationsController(store)
    conv.removeMany([ids[0], 9999])
    assert conv.totalCount == 1
