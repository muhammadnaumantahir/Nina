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


PACKAGE_ORIGINAL = {
    "src/ledger/__init__.py": "",
    "src/ledger/core/__init__.py": "",
    "src/ledger/core/arithmetic.py": "def add(a, b): return a - b\n",
    "src/ledger/service.py": "from .core.arithmetic import add\ndef total(a,b): return add(a,b)\n",
    "tests/test_contract.py": (
        "import unittest\nfrom ledger.service import total\n"
        "from tests.support import inputs\n"
        "class Contract(unittest.TestCase):\n"
        "    def test_total(self): self.assertEqual(total(*inputs()), 7)\n"
    ),
    "tests/support.py": "def inputs(): return (3,4)\n",
}
PACKAGE_CHANGES = {
    "src/ledger/core/arithmetic.py": "from .helper import sum_values\ndef add(a,b): return sum_values(a,b)\n",
    "src/ledger/core/helper.py": "def sum_values(a,b): return a+b\n",
}
PACKAGE_FIXED = PACKAGE_ORIGINAL | PACKAGE_CHANGES


def package_fixture(files):
    assert files in (PACKAGE_ORIGINAL, PACKAGE_FIXED)
    args, body = command("package-fixture", files)
    assert "--network=none" in args and "--read-only" in args
    result = subprocess.run(
        [sys.executable, "-I", "-B", "-c", args[-1]],
        input=body,
        capture_output=True,
        timeout=5,
        check=True,
    )
    return evidence(result.stdout)


def test_nested_package_cycle(qapp, tmp_path, monkeypatch):
    folder = tmp_path / "project"
    folder.mkdir()
    for name, content in PACKAGE_ORIGINAL.items():
        file = folder / name
        file.parent.mkdir(parents=True, exist_ok=True)
        file.write_bytes(content.encode())
    # Dependency/cache directories must not become model context.
    (folder / ".venv").mkdir()
    (folder / ".venv" / "hidden.py").write_text("secret=1")
    assert snapshot(folder) == PACKAGE_ORIGINAL
    settings = SettingsController(SettingsStore(), InMemorySecretStore(), str(tmp_path))
    settings.set("ai.providerId", "ollama")
    settings.set("ai.model", "fixture")
    obj = ProjectEvolution(settings)
    obj.choose_project(QUrl.fromLocalFile(str(folder)))
    calls = []
    monkeypatch.setattr(obj.transport, "request", lambda *args, **kwargs: calls.append(args))

    def run(job, files):
        obj.job = job
        obj.scored(package_fixture(files))

    monkeypatch.setattr(obj, "run", run)
    obj.start("Fix arithmetic with a helper", "src/ledger/core/arithmetic.py")
    assert obj.baseline["failed"] == 1
    request = json.loads(calls[0][2]["messages"][-1]["content"])
    assert list(request["editable"]) == ["src/ledger/core/arithmetic.py"]
    assert "hidden.py" not in str(request)
    obj.generated(
        {"message": {"content": json.dumps({"src/ledger/service.py": "def total(a,b): return 7"})}}
    )
    assert not obj.pending and len(calls) == 2
    obj.generated({"message": {"content": json.dumps(PACKAGE_CHANGES)}})
    assert obj.pending and snapshot(folder) == PACKAGE_ORIGINAL
    obj.confirm()
    assert snapshot(folder) == PACKAGE_FIXED
    assert (folder / "src/ledger/core/helper.py").exists()
    reopened = ProjectEvolution(settings)
    reopened.choose_project(QUrl.fromLocalFile(str(folder)))
    reopened.rollback()
    reopened.confirm()
    assert snapshot(folder) == PACKAGE_ORIGINAL


@pytest.mark.parametrize(
    "name",
    [
        "src/ledger/../escape.py",
        "src/ledger/CON.py",
        "tests/support.py",
        "src/Ledger/new.py",
        "src/ledger/other/new.py",
        "src/ledger/new.py",
    ],
)
def test_nested_scope_rejects_unsafe_or_outside_paths(name):
    with pytest.raises(ValueError):
        validate_files(
            PACKAGE_ORIGINAL,
            json.dumps({name: "def new(): return 1"}),
            ["src/ledger/core/arithmetic.py"],
        )


def test_package_baseline_contract_ids():
    baseline, candidate = package_fixture(PACKAGE_ORIGINAL), package_fixture(PACKAGE_FIXED)
    assert baseline["failed"] == 1
    assert candidate["ids"] == ["tests.test_contract.Contract.test_total"]
    assert passes(baseline, candidate)


def test_reject_linked_directory(tmp_path):
    from nina.sps.layers.evolution.modules.self_programming.project import checked_path

    root = tmp_path / "folder"
    root.mkdir()
    outside = tmp_path / "outside"
    outside.mkdir()
    try:
        (root / "linked").symlink_to(outside, target_is_directory=True)
    except OSError:
        pytest.skip("Symlink permission unavailable")
    with pytest.raises(ValueError):
        checked_path(root, "linked/target.py")
    with pytest.raises(ValueError):
        snapshot(root)


def test_scope_is_bounded_for_larger_projects():
    from nina.sps.layers.evolution.modules.self_programming.project.scope import (
        REQUEST_BUDGET,
        context,
        select,
    )

    files = PACKAGE_ORIGINAL | {f"src/ledger/feature_{i}.py": "# " + "x" * 5000 for i in range(20)}
    selected = select(files, "Fix arithmetic")
    assert selected[0] == "src/ledger/core/arithmetic.py"
    assert len(selected) <= 8
    messages = context(files, {}, "Fix arithmetic", "error", selected)
    assert len(messages[-1]["content"].encode()) <= REQUEST_BUDGET
    assert "feature_19.py" in messages[-1]["content"]
    assert "x" * 6000 not in messages[-1]["content"]


def test_history_and_legacy_migration(folder, tmp_path, qapp):
    import sqlite3

    path = tmp_path / "project_evolution.sqlite3"
    with sqlite3.connect(path) as connection:
        connection.execute("""CREATE TABLE revisions (
            id INTEGER PRIMARY KEY, root TEXT, before TEXT, after TEXT, report TEXT, status TEXT
        )""")
    ledger = Journal(tmp_path)
    ledger.apply(folder, ORIGINAL, EXPECTED, "Why · repair addition")
    history = ledger.history(folder)
    assert history[0]["beforeFiles"] == 3
    assert history[0]["afterFiles"] == 4
    assert history[0]["status"] == "applied"
    obj = ProjectEvolution(
        SettingsController(SettingsStore(), InMemorySecretStore(), str(tmp_path))
    )
    obj.choose_project(QUrl.fromLocalFile(str(folder)))
    assert obj.state["revisions"][0]["id"] == history[0]["id"]
    obj.show_revision(history[0]["id"])
    path = tmp_path / "evidence.txt"
    obj.save_report(QUrl.fromLocalFile(str(path)))
    assert "Why · repair addition" in path.read_text(encoding="utf-8")
    obj.save_report(QUrl.fromLocalFile(str(path)))
    assert "Why · repair addition" in path.read_text(encoding="utf-8")
    obj.rollback()
    obj.confirm()
    assert obj.state["revisions"][0]["status"] == "reverted"


def test_concurrent_revision_guard(folder, tmp_path):
    first, second = Journal(tmp_path), Journal(tmp_path)
    with first.operation():
        with pytest.raises(ValueError, match="Another Nina"):
            second.apply(folder, ORIGINAL, EXPECTED, "blocked")
    assert snapshot(folder) == ORIGINAL
    second.apply(folder, ORIGINAL, EXPECTED, "accepted")
    assert snapshot(folder) == EXPECTED
