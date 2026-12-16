from collections import Counter

import pymupdf

from weakwords.summary_generator import FONT, save_summary_as_pdf, wrap_text
from weakwords.weak_words_loader import WeakWord


def read_pages(path):
    with pymupdf.open(path) as document:
        return [page.get_text() for page in document]


def test_wrap_text_respects_width():
    text = "Ein langer Kommentar " * 20
    lines = wrap_text(text, FONT, 8, 150)
    assert len(lines) > 1
    assert all(pymupdf.get_text_length(line, FONT, 8) <= 150 for line in lines)
    assert " ".join(lines) == " ".join(text.split())


def test_wrap_text_keeps_overlong_word_and_empty_text():
    assert wrap_text("x" * 200, FONT, 8, 50) == ["x" * 200]
    assert wrap_text("", FONT, 8, 50) == [""]


def test_summary_lists_found_words_by_frequency(tmp_path, weak_words):
    oft, usw = weak_words["Menge"]
    einfach, _ = weak_words["Bedienung"]
    output = tmp_path / "zusammenfassung.pdf"

    save_summary_as_pdf(
        tmp_path / "eingabe.pdf",
        weak_words,
        Counter({"Menge": 5}),
        Counter({usw: 1, oft: 4, einfach: 0}),
        output,
    )

    (text,) = read_pages(output)
    assert "Zusammenfassung der Weak-Words Analyse für eingabe.pdf" in text
    assert "Gefundene Weak-Words insgesamt: 5" in text
    assert "Kategorie: Menge - 5 Vorkommen" in text
    assert text.index("Oft: 4") < text.index("Usw.: 1")
    assert "Beschreibung: Wie oft genau?" in text
    assert "Bedienung" not in text
    assert "Einfach" not in text


def test_summary_without_findings(tmp_path, weak_words):
    output = tmp_path / "zusammenfassung.pdf"
    save_summary_as_pdf("eingabe.pdf", weak_words, Counter(), Counter(), output)
    (text,) = read_pages(output)
    assert "Gefundene Weak-Words insgesamt: 0" in text
    assert "Kategorie" not in text


def test_summary_wraps_long_comments_and_adds_pages(tmp_path):
    comment = "Ein sehr ausführlicher Kommentar – mit „Sonderzeichen“ " * 6  # noqa: RUF001
    words = [WeakWord(f"Begriff{i}", comment, "Lang") for i in range(40)]
    output = tmp_path / "zusammenfassung.pdf"

    save_summary_as_pdf(
        "eingabe.pdf",
        {"Lang": words},
        Counter({"Lang": 40}),
        Counter(dict.fromkeys(words, 1)),
        output,
    )

    with pymupdf.open(output) as document:
        assert document.page_count > 1
        for page in document:
            for x0, y0, x1, y1, *_ in page.get_text("words"):
                assert page.rect.contains(pymupdf.Rect(x0, y0, x1, y1))
    text = "".join(read_pages(output))
    assert all(f"Begriff{i}: 1" in text for i in range(40))
    # Zeichen außerhalb von Latin-1 werden ersetzt statt die Ausgabe zu zerstören.
    assert "Kommentar ? mit ?Sonderzeichen?" in " ".join(text.split())
