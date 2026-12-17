"""Deterministische Performance-Regressionstests.

Statt Laufzeiten zu messen (unzuverlässig auf CI-Rechnern) prüfen die Tests die
Eigenschaften, von denen die Laufzeit und die Dateigröße abhängen.
"""

import pymupdf

from weakwords.pdf_processor import highlight_weak_words_in_pdf

LINE = "Das ist oft so, oft (oft) und oftmals einfach zu bedienen, usw."


def dense_pdf(make_pdf, pages=3, lines=40):
    path = make_pdf(*(["\n".join([LINE] * lines)] * pages))
    with pymupdf.open(path) as document:
        assert all(len(page.get_text("words")) > 400 for page in document)
    return path


def test_text_analysis_runs_once_per_page(make_pdf, weak_words, tmp_path, monkeypatch):
    """Die teure Textanalyse darf nicht pro Treffer neu erstellt werden."""
    pdf = dense_pdf(make_pdf)
    calls = []
    original = pymupdf.Page.get_textpage

    def counting_get_textpage(page, *args, **kwargs):
        calls.append(page.number)
        return original(page, *args, **kwargs)

    monkeypatch.setattr(pymupdf.Page, "get_textpage", counting_get_textpage)

    _, counts = highlight_weak_words_in_pdf(pdf, weak_words, tmp_path / "markiert.pdf")

    assert sum(counts.values()) == 3 * 40 * 6
    assert calls == [0, 1, 2]


def test_each_fragment_is_searched_once_per_page(make_pdf, weak_words, tmp_path, monkeypatch):
    """Gleiche Teiltreffer ("oft," "(oft)") werden je Seite nur einmal gesucht."""
    pdf = dense_pdf(make_pdf)
    searched = []
    original = pymupdf.Page.search_for

    def counting_search_for(page, needle, *args, **kwargs):
        searched.append((page.number, needle))
        return original(page, needle, *args, **kwargs)

    monkeypatch.setattr(pymupdf.Page, "search_for", counting_search_for)

    highlight_weak_words_in_pdf(pdf, weak_words, tmp_path / "markiert.pdf")

    assert sorted(searched) == [
        (page, fragment) for page in range(3) for fragment in ("bedienen", "oft")
    ]


def test_marked_pdf_stays_compact(make_pdf, weak_words, tmp_path):
    """Viele Markierungen dürfen die Ausgabedatei nicht aufblähen."""
    pdf = dense_pdf(make_pdf)
    output = tmp_path / "markiert.pdf"

    highlight_weak_words_in_pdf(pdf, weak_words, output)

    uncompressed = tmp_path / "unkomprimiert.pdf"
    with pymupdf.open(output) as document:
        annotations = sum(1 for page in document for _ in page.annots())
        document.save(uncompressed)
    assert annotations == 3 * 40 * 6
    # Dieselben Markierungen ohne Kompression und Objekt-Streams gespeichert
    # brauchen ein Vielfaches an Platz.
    assert output.stat().st_size < uncompressed.stat().st_size / 2
