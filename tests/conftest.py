import logging

import pytest
from reportlab.pdfgen.canvas import Canvas

from weakwords.weak_words_loader import WeakWord


@pytest.fixture(autouse=True)
def _restore_logging():
    """Stellt die Logging-Konfiguration nach jedem Test wieder her."""
    root = logging.getLogger()
    handlers, level = root.handlers[:], root.level
    yield
    for handler in root.handlers:
        if handler not in handlers:
            handler.close()
    root.handlers[:] = handlers
    root.setLevel(level)


@pytest.fixture
def make_pdf(tmp_path):
    """Erzeugt ein PDF; jeder Text wird zu einer Seite, "\\n" beginnt eine neue Zeile."""

    def _make_pdf(*pages, name="dokument.pdf"):
        path = tmp_path / name
        canvas = Canvas(str(path))
        for text in pages:
            canvas.setFont("Helvetica", 11)
            for number, line in enumerate(text.split("\n")):
                canvas.drawString(50, 780 - number * 14, line)
            canvas.showPage()
        canvas.save()
        return path

    return _make_pdf


@pytest.fixture
def weak_words():
    return {
        "Menge": [
            WeakWord("Oft", "Wie oft genau?", "Menge", ("Oftmals",)),
            WeakWord("Usw.", "Was noch?", "Menge"),
        ],
        "Bedienung": [
            WeakWord("Einfach", "Für wen?", "Bedienung"),
            WeakWord("Einfach zu bedienen", "Woran gemessen?", "Bedienung"),
        ],
    }
