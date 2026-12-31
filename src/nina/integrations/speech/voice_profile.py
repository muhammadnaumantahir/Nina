"""Per-user Windows protection. Raw recordings never enter the profile."""

import json
import math
import os
import tempfile
from pathlib import Path


class ProtectedProfile:
    def __init__(self, folder):
        self.path = Path(folder) / "owner.dpapi"

    def save(self, samples):
        import win32crypt

        data = json.dumps(samples, allow_nan=False).encode()
        cipher = win32crypt.CryptProtectData(data, "Nina owner", None, None, None, 1)
        self.path.parent.mkdir(exist_ok=True, parents=True)
        with tempfile.TemporaryDirectory(dir=self.path.parent) as tmp:
            staged = Path(tmp) / "profile"
            staged.write_bytes(cipher)
            os.replace(staged, self.path)

    def load(self):
        if not self.path.exists():
            return []
        import win32crypt

        raw = win32crypt.CryptUnprotectData(self.path.read_bytes(), None, None, None, 1)[1]
        rows = json.loads(raw)
        if (
            len(rows) != 3
            or not 16 <= len(rows[0]) <= 4096
            or any(
                len(v) != len(rows[0]) or not math.isclose(sum(x * x for x in v), 1, abs_tol=0.001)
                for v in rows
            )
        ):
            raise ValueError("Invalid owner profile")
        return rows

    def delete(self):
        self.path.unlink(missing_ok=True)
