"""One user-chosen text or PDF file to send with the next chat message."""

from PySide6.QtCore import Property, QObject, QUrl, Signal, Slot

from nina.sps.layers.knowledge.modules.snapshot_management.vision import read_snapshot
from nina.sps.layers.knowledge.modules.snapshot_management.vision.documents import open_pdf

# Keeps the message plus document inside the chat provider's 16,000 character limit.
LIMIT = 14000
TEXT_TYPES = (".pdf", ".txt", ".md", ".csv", ".py")


class Attachment(QObject):
    changed = Signal()

    def __init__(self, parent=None):
        super().__init__(parent)
        self._name = self._text = self._note = self._error = ""

    @Property(str, notify=changed)
    def name(self):
        return self._name

    @Property(str, notify=changed)
    def text(self):
        return self._text

    @Property(str, notify=changed)
    def note(self):
        return self._note

    @Property(str, notify=changed)
    def error(self):
        return self._error

    @Slot()
    def clear(self):
        self._name = self._text = self._note = self._error = ""
        self.changed.emit()

    @Slot(QUrl)
    def load(self, url):
        self._name = self._text = self._note = self._error = ""
        path = url.toLocalFile()
        try:
            if not path.lower().endswith(TEXT_TYPES):
                raise ValueError("Attach a PDF or text file. Images are under Tools and tasks.")
            text, note = self._pdf(url) if path.lower().endswith(".pdf") else (
                read_snapshot(url)[0], "")
            if not text.strip():
                raise ValueError("No readable text in this file.")
            if len(text) > LIMIT:
                text = text[:LIMIT]
                note = (note + " · " if note else "") + f"only the first {LIMIT:,} characters"
            self._name, self._text, self._note = url.fileName(), text, note
        except ValueError as error:
            self._error = str(error)
        except OSError:
            self._error = "Choose a readable local PDF or a UTF-8 text file up to 32 KB."
        self.changed.emit()

    @staticmethod
    def _pdf(url):
        document = open_pdf(url)
        try:
            pages, length, total = [], 0, document.pageCount()
            for index in range(total):
                page = f"[Page {index + 1}]\n{document.getAllText(index).text().strip()}"
                pages.append(page)
                length += len(page)
                if length >= LIMIT:
                    break
            if not any(page.partition("\n")[2] for page in pages):
                return "", ""
            read = len(pages)
            note = f"first {read} of {total} pages" if read < total else f"{total} page(s)"
            return "\n\n".join(pages), note
        finally:
            document.close()
