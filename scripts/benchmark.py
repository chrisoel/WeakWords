"""Misst Laufzeit und Dateigröße der Weak-Words-Analyse für wachsende PDFs.

Die Test-PDFs werden aus den Absätzen von data/input/testdatei_a.pdf in einem
temporären Ordner erzeugt (volle A4-Seiten mit sehr vielen Treffern je Seite).
Das ist bewusst dichter als ein typisches Dokument und zeigt damit die
Obergrenze. Ausgabe ist eine Markdown-Tabelle.

Aufruf (im Projektordner):  python scripts/benchmark.py [Seitenzahlen ...]
Standard:                   python scripts/benchmark.py 1 10 50 200
"""

import logging
import random
import re
import sys
import tempfile
import time
from pathlib import Path

import pypdfium2 as pdfium
from reportlab.lib.pagesizes import A4
from reportlab.lib.utils import simpleSplit
from reportlab.pdfgen.canvas import Canvas

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from weakwords.config import DEFAULT_LANGUAGES, WEAK_WORDS_FILE  # noqa: E402
from weakwords.pdf_processor import build_matcher, highlight_weak_words_in_pdf  # noqa: E402
from weakwords.summary_generator import save_summary_as_pdf  # noqa: E402
from weakwords.weak_words_loader import load_weak_words  # noqa: E402

FONT_SIZE = 9
LINE_HEIGHT = 11
MARGIN = 40


def make_pdf(path, pages, sentences):
    """Füllt jede Seite mit zufällig gewählten Sätzen, bis sie voll ist."""
    rng = random.Random(1)
    width, height = A4
    canvas = Canvas(str(path), pagesize=A4)
    for _ in range(pages):
        text = ""
        while True:
            candidate = f"{text} {rng.choice(sentences)}".strip()
            lines = simpleSplit(candidate, "Helvetica", FONT_SIZE, width - 2 * MARGIN)
            if len(lines) * LINE_HEIGHT > height - 2 * MARGIN:
                break
            text = candidate
        canvas.setFont("Helvetica", FONT_SIZE)
        y = height - MARGIN
        for line in simpleSplit(text, "Helvetica", FONT_SIZE, width - 2 * MARGIN):
            y -= LINE_HEIGHT
            canvas.drawString(MARGIN, y, line)
        canvas.showPage()
    canvas.save()


def read_sentences(path):
    document = pdfium.PdfDocument(path)
    try:
        page = document[0]
        textpage = page.get_textpage()
        text = " ".join(textpage.get_text_range().split())
        textpage.close()
        page.close()
    finally:
        document.close()
    return re.split(r"(?<=[.!?])\s+", text)


def timed(function, *args):
    start = time.perf_counter()
    result = function(*args)
    return time.perf_counter() - start, result


def main(page_counts):
    logging.disable(logging.INFO)
    sentences = read_sentences(ROOT / "data" / "input" / "testdatei_a.pdf")

    load_time, weak_words = timed(load_weak_words, WEAK_WORDS_FILE, list(DEFAULT_LANGUAGES))
    matcher_time, _ = timed(build_matcher, weak_words)
    print(f"Weak-Words laden: {load_time * 1000:.0f} ms")
    print(f"Suchmuster bauen: {matcher_time * 1000:.0f} ms")
    print()
    print(
        "| Seiten | Treffer | Zählen | Markieren | je Seite "
        "| Zusammenfassung | Eingabe | Markiert |"
    )
    print("| ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |")

    with tempfile.TemporaryDirectory() as temp_dir:
        folder = Path(temp_dir)
        for pages in page_counts:
            source = folder / f"eingabe_{pages}.pdf"
            marked = folder / f"markiert_{pages}.pdf"
            make_pdf(source, pages, sentences)
            count_time, (categories, words) = timed(highlight_weak_words_in_pdf, source, weak_words)
            mark_time, _ = timed(highlight_weak_words_in_pdf, source, weak_words, marked)
            summary_time, _ = timed(
                save_summary_as_pdf, source, weak_words, categories, words, folder / "z.pdf"
            )
            print(
                f"| {pages} | {sum(categories.values())} | {count_time:.2f} s "
                f"| {mark_time:.2f} s | {mark_time / pages * 1000:.0f} ms "
                f"| {summary_time:.2f} s | {source.stat().st_size / 1024:.0f} KB "
                f"| {marked.stat().st_size / 1024:.0f} KB |"
            )


if __name__ == "__main__":
    main([int(argument) for argument in sys.argv[1:]] or [1, 10, 50, 200])
