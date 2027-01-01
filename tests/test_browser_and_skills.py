import shutil
import threading
from pathlib import Path
from unittest.mock import MagicMock

import pytest

from nina.integrations import browser_session, mail_tools, windows_actions
from nina.sps.layers.cognitive.modules.intent_interpretation.assistant_plan import (
    proposal,
    sequence,
)
from nina.sps.runtime.skill_jobs import Jobs
from tests.test_assistant_expansion import tools as tools


def test_worktree(tmp_path):
    j = Jobs(tmp_path)
    stop = threading.Event()

    def build(spec, ops):
        k = j.enqueue("label | " + spec)
        j.stage(k, ops, stop)
        return k, j.get(k)["digest"]

    a = build("upper | a | A", ["upper"])
    j.activate(*a)
    assert j.execute("label", "abc") == "ABC"
    with pytest.raises(ValueError, match="regression"):
        build("lower | B | b", ["lower"])
    with pytest.raises(ValueError):
        build("script | a | A", ["exec"])
    b = build("upper then reverse | ab | BA", ["upper", "reverse"])
    j.activate(*b)
    assert j.execute("label", "ab") == "BA"
    j.rollback("label", b[0])
    assert j.execute("label", "ab") == "AB"
    c = build("upper | z | Z", ["upper"])
    (j.root / f"job-{c[0]}" / "candidate.json").write_text('["lower"]')
    with pytest.raises(ValueError):
        j.activate(*c)
    assert Jobs(tmp_path).head("label") == a[0]


@pytest.mark.parametrize(
    "cmd",
    [
        "mail send a@example.com | Hi | body",
        "shut down computer",
        "build next",
        "activate skill 1",
        "launch app Firefox",
        "move file a | b",
    ],
)
def test_manual(cmd):
    import json

    assert sequence(cmd)
    with pytest.raises(ValueError):
        proposal(json.dumps([cmd]), set())


def test_commands(tools):
    assert sequence("build skill abc | trim then upper | x | X")[0][0] == "create_skill"
    assert sequence("Sargodha mein mausam")[0][0] == "weather"
    assert tools.suite.correct("get hub") == "GitHub"
    tools.suite.track("local", False, 0.5)
    assert "500 ms" in tools.suite.report_health()


def test_file(tmp_path, monkeypatch):
    monkeypatch.setattr(Path, "home", lambda: tmp_path)
    src = tmp_path / "Desktop" / "a.txt"
    dest = tmp_path / "Documents"
    dest.mkdir()
    src.parent.mkdir()
    src.write_text("1")
    arg = f"{src} | {dest}"
    snap = windows_actions.move_plan(arg)
    src.write_text("22")
    with pytest.raises(ValueError):
        windows_actions.move(arg, snap)
    windows_actions.move(arg, windows_actions.move_plan(arg))
    assert (dest / src.name).read_text() == "22"


def test_mail():
    api = MagicMock()
    api.threads.return_value.get.return_value.execute.return_value = {
        "messages": [
            {
                "payload": {
                    "headers": [],
                    "parts": [
                        {"mimeType": "text/plain", "body": {"data": "SGk="}},
                        {"filename": "doc.pdf"},
                    ],
                }
            }
        ]
    }
    text = mail_tools.run(api, "mail_thread", "abc123", threading.Event())
    assert "Hi" in text and "doc.pdf" in text
    api.messages.return_value.send.assert_not_called()
    with pytest.raises(ValueError):
        mail_tools.outgoing("a@b.org\nBcc: x@y.com | a | b")


def test_browser(tmp_path, monkeypatch):
    pytest.importorskip("playwright")
    if not shutil.which("chromium"):
        pytest.skip("Needs Chromium on PATH")
    b = browser_session.Browser(tmp_path, True)
    try:
        b.pool.submit(b._start).result()
        html = """<title>Demo</title><button onclick="document.title='Saved';this.innerText='Saved'">Save</button><label>Name<input></label><label>Password<input type=password></label><table><tr><td>Desk</td></tr></table>"""
        b.pool.submit(
            lambda: b.page.route(
                "https://nina.test/**",
                lambda route: route.fulfill(content_type="text/html", body=html),
            )
        ).result()

        def run(action, arg=""):
            return b.run("browser_" + action, arg, threading.Event(), b.revision)

        assert "Demo" in run("open", "https://nina.test/")
        assert "Save" in run("read")
        assert "verified" in run("fill", "Name | Nina")
        with pytest.raises(ValueError):
            run("fill", "Password | test")
        old = b.revision
        assert "Saved" in run("click", "Save")
        with pytest.raises(ValueError):
            b.run("browser_click", "Saved", threading.Event(), old)
        assert "Desk" in run("table")
    finally:
        b.shutdown()
        b.pool.shutdown(wait=True)


def test_supervision(tools):
    from tests.test_controller import wait_for

    tools.route("build skill demo | upper | abc | ABC")
    assert tools.review.pending and not tools.jobs
    tools.approve()
    assert tools.jobs[0]["stage"] == "queued"
    tools.route("build next")
    tools.approve()
    wait_for(lambda: not tools.working)
    assert tools.jobs[0]["stage"] == "review"
    tools.route("activate skill 1")
    assert not tools.suite.lab.head("demo")
    tools.approve()
    assert tools.suite.lab.execute("demo", "example") == "EXAMPLE"
    tools.route("mail send test@example.org | Test | Body")
    assert tools.review.pending
    tools.blocked.add("gmail")
    tools.approve()
    assert not tools.working and not tools.review.pending


def test_bootstrap(tmp_path, monkeypatch):
    import zipfile
    from scripts import bootstrap_desktop as boot

    monkeypatch.setattr(browser_session, "binary", lambda: "Edge")
    monkeypatch.setattr(shutil, "which", lambda name: None)
    archive = tmp_path / "git.zip"
    with zipfile.ZipFile(archive, "w") as bundle:
        bundle.writestr("cmd/git.exe", "test")
    fetch = MagicMock(return_value=archive)
    monkeypatch.setattr(boot, "fetch", fetch)
    for _ in range(2):
        env = {"LOCALAPPDATA": str(tmp_path)}
        boot.provision_tools(env)
        assert (tmp_path / "Nina/runtime/MinGit-2.53.0/cmd/git.exe").exists()
    fetch.assert_called_once()
