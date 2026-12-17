"""Deterministische Performance-Regressionstests.

Statt Laufzeiten zu messen (unzuverlässig auf CI-Rechnern) prüfen die Tests die
Eigenschaften, von denen die Laufzeit und die Dateigröße abhängen.
"""

import pikepdf
import pypdfium2 as pdfium
from pdf_helpers import read_annotations, read_text

from weakwords.pdf_processor import highlight_weak_words_in_pdf

LINE = "Das ist oft so, oft (oft) und oftmals einfach zu bedienen, usw."
PAGES = 3
LINES = 40
MATCHES_PER_LINE = 6


def dense_pdf(make_pdf):
    path = make_pdf(*(["\n".join([LINE] * LINES)] * PAGES))
    assert all(page.count("oft") >= LINES * 4 for page in read_text(path))
    return path


def test_text_analysis_runs_once_per_page(make_pdf, weak_words, tmp_path, monkeypatch):
    """Die Textanalyse einer Seite darf nicht pro Treffer neu erstellt werden."""
    pdf = dense_pdf(make_pdf)
    calls = []
    original = pdfium.PdfPage.get_textpage

    def counting_get_textpage(page, *args, **kwargs):
        calls.append(page)
        return original(page, *args, **kwargs)

    monkeypatch.setattr(pdfium.PdfPage, "get_textpage", counting_get_textpage)

    counts = highlight_weak_words_in_pdf(
        pdf, weak_words, tmp_path / "markiert.pdf"
    ).weak_word_counts

    assert sum(counts.values()) == PAGES * LINES * MATCHES_PER_LINE
    assert len(calls) == PAGES


def test_identical_highlights_share_appearance(make_pdf, weak_words, tmp_path):
    """Gleich große Markierungen verweisen auf denselben Darstellungsstrom."""
    pdf = dense_pdf(make_pdf)
    output = tmp_path / "markiert.pdf"

    highlight_weak_words_in_pdf(pdf, weak_words, output)

    annotations = read_annotations(output)
    assert len(annotations) == PAGES * LINES * MATCHES_PER_LINE
    # Je Zeile gibt es nur wenige verschiedene Formen ("oft", "oftmals", ...).
    assert len({a.appearance for a in annotations}) <= MATCHES_PER_LINE


def test_marked_pdf_stays_compact(make_pdf, weak_words, tmp_path):
    """Viele Markierungen dürfen die Ausgabedatei nicht aufblähen."""
    pdf = dense_pdf(make_pdf)
    output = tmp_path / "markiert.pdf"
    uncompressed = tmp_path / "unkomprimiert.pdf"

    highlight_weak_words_in_pdf(pdf, weak_words, output)

    with pikepdf.open(output) as document:
        document.save(
            uncompressed,
            object_stream_mode=pikepdf.ObjectStreamMode.disable,
            compress_streams=False,
            stream_decode_level=pikepdf.StreamDecodeLevel.generalized,
        )
    # Dieselben Markierungen ohne Kompression und Objekt-Streams gespeichert
    # brauchen ein Vielfaches an Platz.
    assert output.stat().st_size < uncompressed.stat().st_size / 2
