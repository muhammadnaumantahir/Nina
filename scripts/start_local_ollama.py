"""Start an explicitly configured portable Ollama for the local Windows launcher."""

import os
import socket
import subprocess
from pathlib import Path


def main():
    exe = Path(os.environ["NINA_OLLAMA_EXECUTABLE"])
    if not exe.is_absolute() or not exe.is_file():
        print("Check NINA_OLLAMA_EXECUTABLE. Portable Ollama was not started.")
        return
    try:
        with socket.create_connection(("127.0.0.1", 11434), timeout=0.5):
            return
    except OSError:
        pass
    env = dict(
        os.environ,
        OLLAMA_HOST="127.0.0.1:11434",
        OLLAMA_NO_CLOUD="1",
        OLLAMA_NUM_PARALLEL="1",
        OLLAMA_MAX_LOADED_MODELS="1",
    )
    subprocess.Popen(
        [str(exe), "serve"],
        env=env,
        stdin=subprocess.DEVNULL,
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
        creationflags=subprocess.CREATE_NO_WINDOW,
    )


if __name__ == "__main__":
    main()
