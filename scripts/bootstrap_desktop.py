"""Install Nina's desktop extras and verified local models before starting the app."""

import ctypes
import hashlib
import os
import shutil
import subprocess
import sys
import tempfile
import time
import urllib.request
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
ASSETS = {
    "NINA_SPEAKER_MODEL": (
        "campplus-voxceleb.onnx",
        "https://github.com/k2-fsa/sherpa-onnx/releases/download/speaker-recongition-models/"
        "3dspeaker_speech_campplus_sv_en_voxceleb_16k.onnx",
        "98daf9bcf1c8abf3db374fec4c27a5eda7c58705bb3f180d057b085a72a88bb5",
    ),
    "NINA_GESTURE_MODEL": (
        "gesture_recognizer.task",
        "https://storage.googleapis.com/mediapipe-models/gesture_recognizer/"
        "gesture_recognizer/float16/1/gesture_recognizer.task",
        "97952348cf6a6a4915c2ea1496b4b37ebabc50cbbf80571435643c455f2b0482",
    ),
    "NINA_WHISPER_EXECUTABLE": (
        "whisper-1.7.6.zip",
        "https://github.com/ggml-org/whisper.cpp/releases/download/v1.7.6/whisper-bin-x64.zip",
        "0d2eca299c248f965bd0341bcb219db4b433c7f0c0ce2200d4df85765e8156a9",
    ),
    "NINA_WHISPER_MODEL": (
        "ggml-base.bin",
        "https://huggingface.co/ggerganov/whisper.cpp/resolve/"
        "5359861c739e955e79d9a303bcbc70fb988958b1/ggml-base.bin?download=true",
        "60ed5bc3dd14eea856493d334349b405782ddcaf0028d4b5df4088345fba2efe",
    ),
}
PROBE = """import nina, keyring, webrtcvad, PySide6.QtMultimedia, PySide6.QtQuick
import playwright.sync_api, psutil, httpx, ddgs, googleapiclient.discovery, google_auth_oauthlib.flow
import sherpa_onnx, numpy, mediapipe, cv2, pywinauto, pycaw.pycaw
import screen_brightness_control, winotify, win32crypt, send2trash, PySide6.QtWidgets
assert mediapipe.tasks.vision.GestureRecognizer and sherpa_onnx.SpeakerEmbeddingExtractor
"""


def digest(path):
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def fetch(folder, asset):
    name, url, expected = asset
    target = folder / name
    if target.is_file() and digest(target) == expected:
        return target
    for attempt in range(3):
        print(f"Downloading {name} (attempt {attempt + 1}/3)...", flush=True)
        temp = None
        try:
            with tempfile.NamedTemporaryFile(dir=folder, delete=False) as out:
                temp = Path(out.name)
                with urllib.request.urlopen(url, timeout=120) as response:
                    if not response.geturl().startswith("https://"):
                        raise ValueError("Insecure model redirect.")
                    total = 0
                    while chunk := response.read(1024 * 1024):
                        total += len(chunk)
                        if total > 160 * 1024 * 1024:
                            raise ValueError("Unexpected download size.")
                        out.write(chunk)
                        if total % (16 * 1024 * 1024) == 0:
                            print(f"  {total // 1024 // 1024} MiB", flush=True)
            if digest(temp) != expected:
                raise OSError(f"SHA-256 mismatch for {name}")
            temp.replace(target)
            return target
        except OSError:
            if attempt == 2:
                raise
            time.sleep(2**attempt)
        finally:
            if temp:
                temp.unlink(missing_ok=True)


def unpack(archive):
    folder = archive.with_suffix("")
    folder.mkdir(exist_ok=True)
    with zipfile.ZipFile(archive) as bundle:
        for name in ("whisper-cli.exe", "whisper.dll", "ggml.dll", "ggml-base.dll", "ggml-cpu.dll"):
            data = bundle.read("Release/" + name)
            target = folder / name
            if target.is_file() and digest(target) == hashlib.sha256(data).hexdigest():
                continue
            with tempfile.TemporaryDirectory(dir=folder) as tmp:
                staged = Path(tmp) / name
                staged.write_bytes(data)
                staged.replace(target)
    return folder / "whisper-cli.exe"


def configure(folder, env):
    folder.mkdir(parents=True, exist_ok=True)
    for key, asset in ASSETS.items():
        custom = env.get(key, "").strip()
        if custom and (
            Path(custom).is_file() or (key == "NINA_WHISPER_EXECUTABLE" and shutil.which(custom))
        ):
            continue
        path = fetch(folder, asset)
        if key == "NINA_WHISPER_EXECUTABLE":
            path = unpack(path)
        env[key] = str(path)


def windows_runtime():
    try:
        for dll in ("msvcp140.dll", "vcruntime140_1.dll", "vcomp140.dll"):
            ctypes.WinDLL(dll, winmode=0x800)
    except OSError:
        print("Installing Microsoft Visual C++ runtime. Windows may request approval.", flush=True)
        with tempfile.TemporaryDirectory() as tmp:
            exe = Path(tmp) / "vc_redist.x64.exe"
            urllib.request.urlretrieve("https://aka.ms/vs/17/release/vc_redist.x64.exe", exe)
            subprocess.run(
                [
                    "powershell.exe",
                    "-NoProfile",
                    "-NonInteractive",
                    "-Command",
                    "$s=Get-AuthenticodeSignature -LiteralPath $env:NINA_REDIST; "
                    "if ($s.Status -ne 'Valid' -or $s.SignerCertificate.Subject -notmatch "
                    "'CN=Microsoft Corporation,') {throw 'Invalid Microsoft signature'}; "
                    "$r=Start-Process $env:NINA_REDIST -ArgumentList '"
                    "/install /passive /norestart' "
                    "-Verb RunAs -Wait -PassThru; if ($r.ExitCode -notin 0,3010) {exit 1}",
                ],
                env={**os.environ, "NINA_REDIST": str(exe)},
                check=True,
            )


def dependencies():
    marker = Path(sys.prefix) / ".nina-desktop"
    stamp = digest(ROOT / "pyproject.toml") + str(ROOT) + sys.version
    probe = [sys.executable, "-c", PROBE]
    if (
        marker.exists()
        and marker.read_text(encoding="utf-8") == stamp
        and subprocess.run(probe, stderr=subprocess.DEVNULL).returncode == 0
    ):
        return
    print("Installing Nina desktop, AI and everyday dependencies...", flush=True)
    subprocess.run(
        [
            sys.executable,
            "-m",
            "pip",
            "install",
            "--disable-pip-version-check",
            "--timeout",
            "120",
            "--prefer-binary",
            "-e",
            ".[desktop,ai,everyday]",
        ],
        check=True,
    )
    subprocess.run(probe, check=True)
    marker.write_text(stamp, encoding="utf-8")


def provision_tools(env):
    """Prefer existing Windows tools. Install missing runtimes in user storage."""
    from nina.integrations.browser_session import binary
    if not binary():
        from playwright.sync_api import sync_playwright
        with sync_playwright() as driver:
            needed=not Path(driver.chromium.executable_path).is_file()
        if needed:
            subprocess.run([sys.executable,"-m","playwright","install","chromium"],check=True)
    if shutil.which("git"):
        return
    folder=Path(env["LOCALAPPDATA"])/"Nina"/"runtime"
    folder.mkdir(parents=True,exist_ok=True)
    target=folder/"MinGit-2.53.0"
    if not (target/"cmd"/"git.exe").is_file():
        archive=fetch(folder,("MinGit-2.53.0-64-bit.zip",
             "https://github.com/git-for-windows/git/releases/download/v2.53.0.windows.1/"
             "MinGit-2.53.0-64-bit.zip",
             "82b562c918ec87b2ef5316ed79bb199e3a25719bb871a0f10294acf21ebd08cd"))
        with tempfile.TemporaryDirectory(dir=folder) as tmp:
            staging=Path(tmp)/"git"
            with zipfile.ZipFile(archive) as bundle:
                bundle.extractall(staging)
            if not (staging/"cmd"/"git.exe").is_file():
                raise ValueError("Missing git.exe in MinGit.")
            if target.exists():
                target.rename(folder/("damaged-"+str(time.time_ns())))
            staging.rename(target)
    env["PATH"]=str(target/"cmd")+os.pathsep+env.get("PATH","")


def main():
    os.chdir(ROOT)
    if sys.prefix == sys.base_prefix:
        raise RuntimeError("Run Start-Nina.cmd to use Nina's virtual environment.")
    windows_runtime()
    dependencies()
    env = os.environ.copy()
    if os.name=="nt":
        provision_tools(env)
    configure(Path(env["LOCALAPPDATA"]) / "Nina" / "models", env)
    if env.get("NINA_OLLAMA_EXECUTABLE"):
        subprocess.run([sys.executable, "scripts/start_local_ollama.py"], env=env, check=False)
    return subprocess.call([sys.executable, "-m", "nina"], env=env)


if __name__ == "__main__":
    try:
        sys.exit(main())
    except (OSError, ValueError, RuntimeError, subprocess.CalledProcessError) as error:
        print(f"Nina setup failed: {error}", file=sys.stderr)
        sys.exit(1)
