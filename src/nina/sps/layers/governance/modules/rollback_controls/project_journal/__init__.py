"""Durable, reviewed multi-file changes with recovery of interrupted writes."""

import json
import os
import sqlite3
import tempfile
from pathlib import Path

from nina.sps.layers.evolution.modules.self_programming.project import snapshot, validate_files
from nina.sps.layers.execution.modules.file_operations.patch import replace_file


class Journal:
    def __init__(self, folder):
        if folder:
            Path(folder).mkdir(parents=True, exist_ok=True)
        self.db = sqlite3.connect(
            Path(folder) / "project_evolution.sqlite3" if folder else ":memory:"
        )
        self.db.execute("""CREATE TABLE IF NOT EXISTS revisions (
            id INTEGER PRIMARY KEY, root TEXT, before TEXT, after TEXT,
            report TEXT, status TEXT)""")

    @staticmethod
    def transform(root, current, target):
        if snapshot(root) != current:
            raise ValueError("Project changed. Reload and review again.")
        for name in sorted(current.keys() | target.keys()):
            old, new = current.get(name), target.get(name)
            if old == new:
                continue
            path = root / name
            if old is None:
                # Exclusive creation blocks an unexpected existing file.
                fd, temp = tempfile.mkstemp(dir=root, suffix=".stage")
                try:
                    with os.fdopen(fd, "wb") as fh:
                        fh.write(new.encode())
                        fh.flush()
                        os.fsync(fh.fileno())
                    if os.name == "nt":
                        # Windows rename refuses to overwrite a destination.
                        os.rename(temp, path)
                    else:
                        os.link(temp, path)
                finally:
                    Path(temp).unlink(missing_ok=True)
            elif new is None:
                if path.is_symlink() or path.read_bytes() != old.encode():
                    raise ValueError("File changed during recovery.")
                path.unlink()
            else:
                replace_file(path, old, new)
        if snapshot(root) != target:
            raise ValueError("Project changed during write. Review recovery.")

    def latest(self, root):
        row = self.db.execute(
            """SELECT id,before,after,report,status FROM revisions
            WHERE root=? AND status IN ('prepared','applied','restoring')
            ORDER BY id DESC LIMIT 1""",
            (str(root),),
        ).fetchone()
        if row:
            return row[0], json.loads(row[1]), json.loads(row[2]), row[3], row[4]
        return None

    def apply(self, root, before, after, report):
        # Revalidate the reviewed artifact at the persistence boundary.
        changed = {name: code for name, code in after.items() if before.get(name) != code}
        if validate_files(before, json.dumps(changed)) != after:
            raise ValueError("Revision does not preserve all original files.")
        if snapshot(root) != before:
            raise ValueError("Project changed. Reload and review again.")
        row = self.latest(root)
        if row and row[4] != "applied":
            raise ValueError("Review interrupted revision recovery first.")
        with self.db:
            key = self.db.execute(
                "INSERT INTO revisions(root,before,after,report,status) VALUES (?,?,?,?,?)",
                (str(root), json.dumps(before), json.dumps(after), report, "prepared"),
            ).lastrowid
        # A failure leaves a durable prepared record. Recovery needs separate review.
        self.transform(root, before, after)
        with self.db:
            self.db.execute("UPDATE revisions SET status='applied' WHERE id=?", (key,))

    def review(self, root):
        row = self.latest(root)
        if not row:
            return None
        key, before, after, report, status = row
        current = snapshot(root)
        if status == "applied" and current != after:
            raise ValueError("Project has external changes. Rollback blocked.")
        if status != "applied":
            if any(
                current.get(k) not in (before.get(k), after.get(k))
                for k in current.keys() | before.keys() | after.keys()
            ):
                raise ValueError("External changes prevent automatic recovery.")
        return key, current, before, report

    def undo(self, root, key, current, target):
        row = self.review(root)
        if not row or row[:3] != (key, current, target):
            raise ValueError("Recovery state changed. Review again.")
        with self.db:
            self.db.execute("UPDATE revisions SET status='restoring' WHERE id=?", (key,))
        self.transform(root, current, target)
        with self.db:
            self.db.execute("UPDATE revisions SET status='reverted' WHERE id=?", (key,))
