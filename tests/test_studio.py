import base64
import json
import sys

import pytest
from PySide6.QtCore import QUrl

from nina.application.studio import Studio
from nina.sps.layers.verification.modules.test_orchestration.container import (
    test_command as docker_args,
)
from tests.test_controller import wait_for


def test_patch_undo_and_conflict(qapp, tmp_path):
    path = tmp_path / "example.py"
    path.write_bytes(b"a=1\r\n")
    studio = Studio()
    studio.openFile(QUrl.fromLocalFile(str(path)))
    studio.review("Apply", "a=2\n", "", "")
    assert "+a=2" in studio.output and path.read_bytes() == b"a=1\r\n"
    studio.confirm()
    assert path.read_bytes() == b"a=2\r\n"
    studio.review("Undo", "", "", "")
    studio.confirm()
    assert path.read_bytes() == b"a=1\r\n"
    studio.review("Apply", "a=3", "", "")
    path.write_text("outside")
    studio.confirm()
    assert path.read_text() == "outside"
    studio.review("Apply", "def bad(:", "", "")
    assert not studio.pending


def test_github_review_and_single_confirmation(qapp, monkeypatch):
    s = Studio()
    calls = []
    monkeypatch.setattr(s, "start", lambda *args: calls.append(args))
    s.review("GitHub", "x=2", "test/project", "src/a.py")
    assert calls[-1][-1][-1].endswith("?ref=main")
    from nina.sps.layers.execution.modules.file_operations.patch import github_change

    raw = json.dumps(
        dict(
            sha="b" * 40, type="file", encoding="base64", content=base64.b64encode(b"x=1").decode()
        )
    )
    changes, body = github_change(raw, "x=2")
    assert "x=1" in changes and json.loads(body)["sha"] == "b" * 40
    s.pending = ("Commit to main", body)
    s.confirm()
    s.confirm()
    assert len(calls) == 2 and "PUT" in calls[-1][2]
    s.review("GitHub", "x=2", "test/project", "../file.py")
    assert len(calls) == 2


@pytest.mark.parametrize("value,expected", [(1, "Passed"), (2, "Failed")])
def test_runner_protocol(qapp, value, expected):
    args = docker_args("fixture")
    assert "--network=none" in args and "--read-only" in args
    fixture = f"import unittest\nclass T(unittest.TestCase):\n def test_it(self): self.assertEqual(1,{value})"
    s = Studio()
    s.start("test", sys.executable, ["-I", "-B", "-c", args[-1]], fixture.encode())
    assert wait_for(lambda: not s.proc, 3000)
    assert s.output.startswith(expected) and "Ran 1 test" in s.output
