from datetime import datetime

import pytest

from nina.application.planner import Planner
from nina.sps.layers.cognitive.modules.task_planning.agenda import Agenda
from nina.sps.layers.verification.modules.validation.python_source import github_url, inspect_source


def test_snooze_survives_restart(tmp_path):
    agenda = Agenda(tmp_path)
    agenda.add("Read", "2030-04-05 17:00")
    now = datetime(2030, 4, 5, 17, 12)
    key = agenda.next_alert(now)["id"]
    agenda.snooze(key, now)
    agenda.db.close()
    agenda = Agenda(tmp_path)
    assert not agenda.next_alert(datetime(2030, 4, 5, 17, 21))
    assert agenda.next_alert(datetime(2030, 4, 5, 17, 22))["id"] == key
    agenda.db.close()


def test_overdue_after_restart_and_acknowledge(tmp_path, qapp):
    planner = Planner(tmp_path)
    assert not planner.add("Task", "bad date")
    assert planner.add("Future", "2099-09-17 09:30")
    assert planner.add("Past", "2001-01-01 12:00")
    assert not planner.add("Past", "2001-01-01 12:00")
    assert planner.alert["title"] == "Past"
    key = planner.alert["id"]
    planner.store.db.close()
    planner.timer.stop()
    planner = Planner(tmp_path)
    assert planner.alert["id"] == key
    planner.change(key, "dismiss")
    assert not planner.alert
    assert not Agenda(tmp_path).next_alert(datetime.now())
    planner.change(key, "complete")
    planner.change(key, "reopen")
    assert planner.alert["id"] == key
    planner.change(key, "remove")
    assert len(planner.tasks) == 1 and not planner.alert


def test_source_diagnostics_never_execute(tmp_path):
    marker = tmp_path / "marker"
    report = inspect_source(f"open({str(marker)!r}, 'w')\ndef test_a(x=[]): pass")
    assert "Mutable default" in report and "1 test candidates" in report
    assert not marker.exists()
    assert "Line 1" in inspect_source("def broken(:\n")
    assert "outside function" in inspect_source("return 3")


def test_github_navigation():
    assert github_url("owner/repo", "Pull requests") == "https://github.com/owner/repo/pulls"
    for target in ["owner/..", "a/b?redirect=x", "https://example.org/x", "a/b/c"]:
        with pytest.raises(ValueError):
            github_url(target, "Code")


def test_calendar_once(tmp_path, qapp):
    from PySide6.QtCore import QUrl

    p = Planner(tmp_path)
    path = tmp_path / "event.ics"
    url = QUrl.fromLocalFile(str(path)).toString()
    assert not p.review("Calendar", "", "Day", "body", "oops", 30)
    assert "Guest" in p.review(
        "Calendar", "Guest@example.org", "Day", "Hello,\nNina", "2027-02-01 23:45", 30
    )
    assert "saved" in p.confirm(url)
    data = path.read_bytes()
    assert b"DTEND:20270202T001500" in data and b"Hello\\,\\nNina" in data
    assert "again" in p.confirm(url)
    p.review("Calendar", "", "new", "", "2027-02-01 23:45", 30)
    assert "Could not save" in p.confirm(url) and path.read_bytes() == data


def test_mail_handoff(qapp, monkeypatch):
    from PySide6.QtGui import QDesktopServices

    sent = []
    monkeypatch.setattr(
        QDesktopServices, "openUrl", lambda url: sent.append(bytes(url.toEncoded())) or True
    )
    p = Planner("")
    assert not p.review("Email", "x@example.org?bcc=a", "A", "", "", 30)
    assert not p.review("Email", "x@example.org", "A\nB", "", "", 30)
    assert p.review("Email", "x@example.org", "A & B", "hi &bcc=z", "", 30)
    assert not sent
    p.confirm("")
    p.confirm("")
    assert len(sent) == 1 and b"%26bcc" in sent[0]


def test_edit_task_reschedules_and_persists(tmp_path):
    agenda = Agenda(tmp_path)
    agenda.add("Read", "2030-04-05 17:00")
    key = agenda.rows()[0]["id"]
    agenda.change(key, "dismiss")
    agenda.edit(key, "Read next chapter", "2030-04-05 18:00")
    agenda.db.close()
    fresh = Agenda(tmp_path)
    assert fresh.rows()[0]["title"] == "Read next chapter"
    assert not fresh.next_alert(datetime(2030, 4, 5, 17, 59))
    assert fresh.next_alert(datetime(2030, 4, 5, 18, 0))["id"] == key
    with pytest.raises(ValueError):
        fresh.edit("unknown", "missing", "")
    fresh.db.close()
