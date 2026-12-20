"""Persistent local full-text retrieval with bounded, source-addressable chunks."""

import re
import sqlite3
from pathlib import Path


class Index:
    def __init__(self, folder):
        db = ":memory:"
        if folder:
            Path(folder).mkdir(parents=True, exist_ok=True)
            db = Path(folder) / "knowledge.sqlite3"
        self.db = sqlite3.connect(db)
        self.db.execute(
            "CREATE VIRTUAL TABLE IF NOT EXISTS chunks USING fts5(path UNINDEXED, line UNINDEXED, body, tokenize='unicode61')"
        )

    def add(self, path):
        path = Path(path)
        if (
            not path.is_absolute()
            or path.is_symlink()
            or path.suffix.lower() not in {".py", ".txt", ".md", ".csv"}
            or not path.is_file()
            or path.stat().st_size > 1024**2
        ):
            raise ValueError("Choose a local text, Markdown, CSV or Python file up to 1 MiB.")
        lines = path.read_text(encoding="utf-8-sig").splitlines()
        chunks = []
        buf = ""
        start = 1
        for i, line in enumerate(lines, 1):
            if len(buf) + len(line) > 900:
                if buf.strip():
                    chunks.append((str(path), start, buf))
                start = i
                buf = ""
            for j in range(0, len(line), 900):
                if j:
                    chunks.append((str(path), i, buf))
                    buf = ""
                buf += line[j : j + 900]
            buf += "\n"
        if buf.strip():
            chunks.append((str(path), start, buf))
        if not chunks:
            raise ValueError("No text found.")
        with self.db:
            self.db.execute("DELETE FROM chunks WHERE path=?", (str(path),))
            self.db.executemany("INSERT INTO chunks VALUES (?,?,?)", chunks)

    def remove(self, path):
        with self.db:
            self.db.execute("DELETE FROM chunks WHERE path=?", (path,))

    def sources(self):
        return [r[0] for r in self.db.execute("SELECT DISTINCT path FROM chunks ORDER BY path")]

    def search(self, query):
        words = list(dict.fromkeys(re.findall(r"\w{2,}", query.casefold())))[:20]
        if not words:
            return []
        # Avoid common question words crowding relevant passages out of the top four.
        filler = {"what", "is", "how", "the", "are", "does", "کیا", "کا", "کی", "ہے", "ہیں"}
        words = [word for word in words if word not in filler] or words
        expression = " OR ".join('"' + word + '"' for word in words)
        rows = self.db.execute(
            "SELECT path,line,body FROM chunks WHERE chunks MATCH ? ORDER BY rank LIMIT 4",
            (expression,),
        )
        return [
            f"[{i}] {path} · line {line}\n{body.strip()}"
            for i, (path, line, body) in enumerate(rows, 1)
        ]
