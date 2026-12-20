import json
import subprocess
import sys

import pytest
from PySide6.QtCore import QUrl

from nina.application.project_evolution import ProjectEvolution
from nina.core.settings import SettingsStore
from nina.core.settings_controller import SettingsController
from nina.platform.security.secret_store import InMemorySecretStore
from nina.sps.layers.evolution.modules.self_programming.project import snapshot, validate_files
from nina.sps.layers.governance.modules.rollback_controls.project_journal import Journal
from nina.sps.layers.verification.modules.sandbox_validation.comparison import evidence, passes
from nina.sps.layers.verification.modules.sandbox_validation.project import command

ORIGINAL = {
    "math_ops.py": "def add(a, b): return a - b\n",
    "service.py": "from math_ops import add\ndef total(a, b): return add(a, b)\n",
    "test_contract.py": (
        "import unittest\nfrom service import total\n"
        "class Contract(unittest.TestCase):\n"
        "    def test_sum(self): self.assertEqual(total(2, 3), 5)\n"
    ),
}
PROPOSAL = {
    "math_ops.py": "from helper import combine\ndef add(a, b): return combine(a, b)\n",
    "service.py": "from math_ops import add\ndef total(a, b): return add(a,b)\n",
    "helper.py": "def combine(a, b): return a + b\n",
}
EXPECTED = ORIGINAL | PROPOSAL


def fixed_fixture(files):
    # Only checked-in fixtures run on the host. Real candidates use Docker.
    assert files in (ORIGINAL, EXPECTED)
    args, body = command("test", files)
    assert "--network=none" in args and "--read-only" in args
    result = subprocess.run(
        [sys.executable, "-I", "-B", "-c", args[-1]],
        input=body,
        capture_output=True,
        timeout=5,
        check=True,
    )
    return evidence(result.stdout)


@pytest.fixture
def folder(tmp_path):
    root = tmp_path / "project"
    root.mkdir()
    for name, code in ORIGINAL.items():
        (root / name).write_bytes(code.encode())
    return root


def test_multi_file_cycle(folder, tmp_path, qapp, monkeypatch):
    settings = SettingsController(SettingsStore(), InMemorySecretStore(), str(tmp_path))
    settings.set("ai.providerId", "ollama")
    settings.set("ai.model", "fixture")
    settings.set("ai.codingModel", "coder")
    obj = ProjectEvolution(settings)
    obj.choose_project(QUrl.fromLocalFile(str(folder)))
    calls = []
    monkeypatch.setattr(obj.transport, "request", lambda *args, **kwargs: calls.append(args))

    def run(job, files):
        obj.job = job
        obj.scored(fixed_fixture(files))

    monkeypatch.setattr(obj, "run", run)
    obj.start("Repair sum across components and extract helper")
    assert calls[0][2]["model"] == "coder"
    assert obj.baseline["failed"] == 1
    obj.generated({"message": {"content": json.dumps({"test_contract.py": "pass"})}})
    assert len(calls) == 2
    obj.generated({"message": {"content": json.dumps(PROPOSAL)}})
    assert obj.state["action"]
    assert snapshot(folder) == ORIGINAL
    obj.confirm()
    assert snapshot(folder) == EXPECTED
    other = ProjectEvolution(settings)
    other.choose_project(QUrl.fromLocalFile(str(folder)))
    assert other.state["undo"]
    other.rollback()
    assert snapshot(folder) == EXPECTED
    other.confirm()
    assert snapshot(folder) == ORIGINAL
    assert not (folder / "helper.py").exists()


@pytest.mark.parametrize(
    "changes",
    [
        {"../bad.py": "x=1"},
        {"Test_contract.py": "x=1"},
        {"Math_ops.py": "x=1"},
        {"CON.py": "x=1"},
        {"math_ops.py": "def add(a): return a"},
        {"evil.py": "not python !"},
    ],
)
def test_reject_bad_proposals(changes):
    with pytest.raises((SyntaxError, ValueError)):
        validate_files(ORIGINAL, json.dumps(changes))


def test_recovery_after_interrupted_publish(folder, tmp_path, monkeypatch):
    ledger = Journal(tmp_path)
    transform = Journal.transform

    def interrupted(root, before, after):
        (root / "helper.py").write_bytes(after["helper.py"].encode())
        raise OSError("simulated interruption")

    monkeypatch.setattr(Journal, "transform", staticmethod(interrupted))
    with pytest.raises(OSError):
        ledger.apply(folder, ORIGINAL, EXPECTED, "fixture")
    ledger.db.close()
    monkeypatch.setattr(Journal, "transform", staticmethod(transform))
    reopened = Journal(tmp_path)
    key, current, target, _ = reopened.review(folder)
    assert current == ORIGINAL | {"helper.py": PROPOSAL["helper.py"]}
    with pytest.raises(ValueError, match="Recover|recovery"):
        reopened.apply(folder, current, EXPECTED, "next")
    reopened.undo(folder, key, current, target)
    assert snapshot(folder) == ORIGINAL


def test_external_edit_blocks_rollback(folder, tmp_path):
    ledger = Journal(tmp_path)
    ledger.apply(folder, ORIGINAL, EXPECTED, "fixture")
    (folder / "math_ops.py").write_text("external=1\n")
    with pytest.raises(ValueError, match="external"):
        ledger.review(folder)


def test_coverage_comparison():
    assert passes(fixed_fixture(ORIGINAL), fixed_fixture(EXPECTED))


def test_journal_rejects_test_edits_and_module_removals(folder, tmp_path):
    ledger = Journal(tmp_path)
    for after in (
        EXPECTED | {"test_contract.py": "pass\n"},
        {k: v for k, v in EXPECTED.items() if k != "service.py"},
    ):
        with pytest.raises(ValueError):
            ledger.apply(folder, ORIGINAL, after, "untrusted revision")
        assert snapshot(folder) == ORIGINAL and ledger.latest(folder) is None
    ledger.db.close()
