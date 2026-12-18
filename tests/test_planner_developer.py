from datetime import datetime

import pytest

from nina.application.planner import Planner
from nina.sps.layers.cognitive.modules.task_planning.agenda import Agenda
from nina.sps.layers.verification.modules.validation.python_source import github_url, inspect_source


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
