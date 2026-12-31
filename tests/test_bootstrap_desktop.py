import hashlib
import io
import zipfile
from types import SimpleNamespace

import pytest

from scripts import bootstrap_desktop as boot


class Response(io.BytesIO):
    def geturl(self):
        return "https://example.org/file"


def test_offline_reuse_and_repair(tmp_path, monkeypatch):
    data = b"fixture"
    asset = ("model", "https://example.org/file", hashlib.sha256(data).hexdigest())
    calls = []

    def download(url, timeout):
        calls.append(url)
        return Response(data)

    monkeypatch.setattr(boot.urllib.request, "urlopen", download)
    path = boot.fetch(tmp_path, asset)
    assert boot.fetch(tmp_path, asset) == path
    assert len(calls) == 1
    path.write_bytes(b"damaged")
    assert boot.fetch(tmp_path, asset).read_bytes() == data
    assert len(calls) == 2


def test_mismatch_never_published(tmp_path, monkeypatch):
    monkeypatch.setattr(boot.time, "sleep", lambda _: None)
    monkeypatch.setattr(boot.urllib.request, "urlopen", lambda *a, **kw: Response(b"bad"))
    with pytest.raises(OSError, match="SHA-256"):
        boot.fetch(tmp_path, boot.ASSETS["NINA_SPEAKER_MODEL"])
    assert not list(tmp_path.iterdir())


def test_preserve_custom(tmp_path, monkeypatch):
    f = tmp_path / "custom"
    f.touch()
    env = dict.fromkeys(boot.ASSETS, str(f))
    monkeypatch.setattr(boot, "fetch", lambda *_: pytest.fail("unexpected download"))
    boot.configure(tmp_path, env)
    assert all(p == str(f) for p in env.values())


def test_extract_allowlist(tmp_path):
    path = tmp_path / "cli.zip"
    with zipfile.ZipFile(path, "w") as archive:
        for name in ("whisper-cli.exe", "whisper.dll", "ggml.dll", "ggml-base.dll", "ggml-cpu.dll"):
            archive.writestr("Release/" + name, b"demo")
        archive.writestr("../outside", b"unexpected")
    exe = boot.unpack(path)
    exe.write_bytes(b"broken")
    assert boot.unpack(path).read_bytes() == b"demo"
    assert not (tmp_path / "outside").exists()


def test_upgrade_existing_venv(tmp_path, monkeypatch):
    calls = []
    monkeypatch.setattr(boot.sys, "prefix", str(tmp_path))

    def run(args, **kwargs):
        calls.append(args)
        return SimpleNamespace(returncode=0)

    monkeypatch.setattr(boot.subprocess, "run", run)
    boot.dependencies()
    boot.dependencies()
    assert sum(".[desktop,ai,everyday]" in call for call in calls) == 1


def test_launch_with_paths(tmp_path, monkeypatch):
    monkeypatch.setattr(boot.sys, "prefix", str(tmp_path))
    monkeypatch.setenv("LOCALAPPDATA", str(tmp_path))
    monkeypatch.delenv("NINA_OLLAMA_EXECUTABLE", raising=False)
    monkeypatch.setattr(boot, "windows_runtime", lambda: None)
    monkeypatch.setattr(boot, "dependencies", lambda: None)
    monkeypatch.setattr(
        boot, "configure", lambda folder, env: env.update(dict.fromkeys(boot.ASSETS, str(folder)))
    )

    def start(args, env):
        assert args[-2:] == ["-m", "nina"]
        assert all(env[k] == str(tmp_path / "Nina" / "models") for k in boot.ASSETS)
        return 0

    monkeypatch.setattr(boot.subprocess, "call", start)
    assert boot.main() == 0
