import logging

import pymupdf
import pytest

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
    """Erzeugt ein PDF; jeder übergebene Text wird zu einer Seite."""

    def _make_pdf(*pages, name="dokument.pdf"):
        path = tmp_path / name
        with pymupdf.open() as document:
            for text in pages:
                document.new_page().insert_text((50, 72), text, fontsize=11)
            document.save(path)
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
