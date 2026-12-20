import json
import subprocess
import sys

import pytest
from PySide6.QtCore import QUrl

from nina.application.evolution import Evolution
from nina.core.settings import SettingsStore
from nina.core.settings_controller import SettingsController
from nina.platform.security.secret_store import InMemorySecretStore
from nina.sps.layers.evolution.modules.self_programming.cycle import check
from nina.sps.layers.verification.modules.sandbox_validation.comparison import (
    command,
    evidence,
    passes,
)

SOURCE = "def add(a,b): return a-b\n"
FIX = "def add(a,b): return a+b\n"
TESTS = """import unittest
import candidate
class Math(unittest.TestCase):
    def test_sum(self): self.assertEqual(candidate.add(2,3),5)
"""


def fixture_run(source, tests):
    args, body = command("test", source, tests)
    assert "--network=none" in args and "--read-only" in args
    # Only fixed, repository-owned fixtures use the host interpreter in tests.
    assert source in (SOURCE, FIX) and tests == TESTS
    r = subprocess.run(
        [sys.executable, "-I", "-B", "-c", args[-1]],
        input=body,
        capture_output=True,
        check=True,
        timeout=5,
    )
    return evidence(r.stdout)


@pytest.fixture
def cycle(tmp_path, qapp, monkeypatch):
    settings = SettingsController(SettingsStore(), InMemorySecretStore(), str(tmp_path))
    settings.set("ai.providerId", "ollama")
    settings.set("ai.model", "fixture")
    obj = Evolution(settings)
    for name, content, is_test in [("module.py", SOURCE, False), ("checks.py", TESTS, True)]:
        p = tmp_path / name
        p.write_bytes(content.encode())
        obj.choose(QUrl.fromLocalFile(str(p)), is_test)
    obj.calls = []
    monkeypatch.setattr(obj.transport, "request", lambda *a, **kw: obj.calls.append(a))

    def run(job, source):
        obj.job = job
        obj.scored(fixture_run(source, obj.tests))

    monkeypatch.setattr(obj, "run", run)
    return obj


def test_repair_review_restart_rollback(cycle):
    cycle.start("fix sum")
    assert "AssertionError" in str(cycle.calls)
    cycle.generated({"message": {"content": "def wrong(): pass"}})
    assert len(cycle.calls) == 2
    cycle.generated({"message": {"content": FIX}})
    assert cycle.state["action"] and cycle.path.read_text() == SOURCE
    assert "1 failures" in cycle.output and "0 failures" in cycle.output
    cycle.confirm()
    assert cycle.path.read_text() == FIX
    fresh = Evolution(cycle.settings)
    fresh.choose(QUrl.fromLocalFile(str(cycle.path)), False)
    assert fresh.state["undo"]
    fresh.rollback()
    assert fresh.path.read_text() == FIX
    fresh.confirm()
    assert fresh.path.read_text() == SOURCE


def test_candidate_cannot_replace_an_existing_function_with_a_value():
    with pytest.raises(ValueError, match="masks"):
        check(SOURCE, FIX + "add = None\n")


def test_retry_keeps_definition_list_and_coding_route(cycle):
    cycle.settings.set("ai.codingModel", "coder")
    cycle.start("add a feature")
    cycle.generated({"message": {"content": "def other(): pass"}})
    assert len(cycle.calls) == 2
    for call in cycle.calls:
        assert call[2]["model"] == "coder"
        assert "definitions: add" in call[2]["messages"][-1]["content"]
    assert cycle.path.read_text() == SOURCE and not cycle.pending


def test_attempt_limit(cycle):
    cycle.start("repair")
    for _ in range(4):
        cycle.generated({"message": {"content": "not valid python!"}})
    assert len(cycle.calls) == 3 and not cycle.pending and not cycle.job
    assert "limit" in cycle.output


@pytest.mark.parametrize("target", ["path", "test_path"])
def test_no_stale_write(cycle, target):
    cycle.start("repair")
    cycle.generated({"message": {"content": FIX}})
    getattr(cycle, target).write_text("# new")
    cycle.confirm()
    assert not cycle.pending and cycle.path.read_text() != FIX


def test_cancel_and_cloud(cycle):
    cycle.start("repair")
    cycle.settings.set("ai.providerId", "openai")
    cycle.generated({"message": {"content": FIX}})
    cycle.start("repair")
    assert not cycle.pending and len(cycle.calls) == 1 and not cycle.job


def test_reject_coverage_loss():
    before = fixture_run(SOURCE, TESTS)
    after = fixture_run(FIX, TESTS)
    assert not passes(before, before)
    assert passes(before, after)
    for patch in [{"ids": ["new"]}, {"skipped": 1}, {"ok": False}]:
        assert not passes(before, {**after, **patch})
    with pytest.raises(ValueError):
        evidence(json.dumps({"ids": []}))
    with pytest.raises(ValueError):
        check(SOURCE, "def add(a): return a")


def test_wake_repair_demo():
    from pathlib import Path

    path = Path(
        "examples/evolution/wake_before.py"
    )
    original = path.read_text()
    checks = Path("examples/evolution/check_wake.py").read_text()

    def run(source):
        args, body = command("fixture", source, checks)
        proc = subprocess.run(
            [sys.executable, "-I", "-B", "-c", args[-1]],
            input=body,
            capture_output=True,
            check=True,
            timeout=5,
        )
        return evidence(proc.stdout)

    baseline = run(original)
    improved = run(original.replace("[ ,]+", "[ ,-]+"))
    assert passes(baseline, improved)
    assert len(improved["ids"]) == 4


@pytest.mark.parametrize(
    "old,new",
    [
        ("@property", "@classmethod"),
        ("-> int", "-> str"),
        ("class Item(object)", "class Item(dict)"),
        ("def amount(self)", "async def amount(self)"),
        ("return 1", "return 2\n    def amount(self): return 1"),
    ],
)
def test_reject_interface_drift(old, new):
    source = "class Item(object):\n    @property\n    def amount(self) -> int: return 1\n"
    with pytest.raises(ValueError, match="signature"):
        check(source, source.replace(old, new))


def test_extend_class_without_breaking_setter():
    source = """class Item:
    @property
    def amount(self): return self._value
    @amount.setter
    def amount(self, value): self._value = value
"""
    candidate = source + "    def double(self): return self.amount * 2\n"
    assert check(source, candidate)[0] == candidate
    with pytest.raises(ValueError, match="signature"):
        check(source, candidate.replace("@property", "@staticmethod"))


def test_failed_write_cannot_create_phantom_rollback(cycle):
    cycle.path.write_bytes(FIX.encode())
    with pytest.raises(ValueError):
        cycle.ledger.commit(cycle.path, SOURCE, FIX, "stale")
    assert cycle.ledger.checkpoint(cycle.path, FIX) is None


def test_sequential_rollback_across_two_changes(cycle):
    extended = FIX + "def square(a): return a * a\n"
    for before, after in [(SOURCE, FIX), (FIX, extended)]:
        cycle.ledger.commit(cycle.path, before, after, "verified fixture")
    for current, expected in [(extended, FIX), (FIX, SOURCE)]:
        key = cycle.ledger.checkpoint(cycle.path, current)[0]
        assert cycle.ledger.undo(cycle.path, current, key) == expected
        assert cycle.path.read_bytes() == expected.encode()
    assert cycle.ledger.checkpoint(cycle.path, SOURCE) is None
