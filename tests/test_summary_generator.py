from collections import Counter

import pypdfium2 as pdfium
import pytest
from pdf_helpers import read_text
from reportlab.pdfbase.pdfmetrics import stringWidth

from weakwords.summary_generator import (
    FONT,
    REPORT_LANGUAGES,
    default_report_language,
    save_summary_as_pdf,
    wrap_text,
)
from weakwords.weak_words_loader import Findings, WeakWord


def read_pages(path):
    return read_text(path)


def all_chars_inside_page(path):
    document = pdfium.PdfDocument(path)
    try:
        for index in range(len(document)):
            page = document[index]
            width, height = page.get_size()
            textpage = page.get_textpage()
            for char in range(textpage.count_chars()):
                left, bottom, right, top = textpage.get_charbox(char)
                if not (0 <= left <= right <= width and 0 <= bottom <= top <= height):
                    return False
            textpage.close()
            page.close()
        return True
    finally:
        document.close()


def test_wrap_text_respects_width():
    text = "Ein langer Kommentar " * 20
    lines = wrap_text(text, FONT, 8, 150)
    assert len(lines) > 1
    assert all(stringWidth(line, FONT, 8) <= 150 for line in lines)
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
        Findings(Counter({"Menge": 5}), Counter({usw: 1, oft: 4, einfach: 0})),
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
    save_summary_as_pdf("eingabe.pdf", weak_words, Findings(Counter(), Counter()), output)
    (text,) = read_pages(output)
    assert "Gefundene Weak-Words insgesamt: 0" in text
    assert "Kategorie" not in text


def test_summary_wraps_long_comments_and_adds_pages(tmp_path):
    comment = "Ein sehr ausführlicher Kommentar – mit „Sonderzeichen“ → ✓ " * 6  # noqa: RUF001
    words = [WeakWord(f"Begriff{i}", comment, "Lang") for i in range(40)]
    output = tmp_path / "zusammenfassung.pdf"

    save_summary_as_pdf(
        "eingabe.pdf",
        {"Lang": words},
        Findings(Counter({"Lang": 40}), Counter(dict.fromkeys(words, 1))),
        output,
    )

    pages = read_pages(output)
    assert len(pages) > 1
    assert all_chars_inside_page(output)
    text = " ".join(pages)
    assert all(f"Begriff{i}: 1" in text for i in range(40))
    # Zeichen der Standardschrift bleiben erhalten, alle anderen werden ersetzt
    # statt die Ausgabe zu zerstören.
    assert "Kommentar – mit „Sonderzeichen“ ? ?" in text  # noqa: RUF001


def test_summary_in_english(tmp_path, weak_words):
    oft, _ = weak_words["Menge"]
    output = tmp_path / "summary.pdf"

    save_summary_as_pdf(
        "input.pdf",
        weak_words,
        Findings(Counter({"Menge": 4}), Counter({oft: 4})),
        output,
        language="english",
    )

    (text,) = read_pages(output)
    assert "Summary of the weak words analysis for input.pdf" in text
    assert "Weak words found in total: 4" in text
    assert "Category: Menge - occurrences: 4" in text
    assert "Description: Wie oft genau?" in text
    assert pdfium.PdfDocument(output).get_metadata_dict()["Title"] == (
        "Weak words analysis for input.pdf"
    )


def test_summary_rejects_unknown_language(tmp_path, weak_words):
    with pytest.raises(ValueError, match="Unbekannte Berichtssprache 'klingonisch'"):
        save_summary_as_pdf(
            "input.pdf",
            weak_words,
            Findings(Counter(), Counter()),
            tmp_path / "x.pdf",
            language="klingonisch",
        )
    assert not (tmp_path / "x.pdf").exists()


@pytest.mark.parametrize(
    ("languages", "expected"),
    [
        (["deutsch"], "deutsch"),
        (["english", "deutsch"], "deutsch"),
        (["english"], "english"),
        (["francais"], "english"),
    ],
)
def test_default_report_language(languages, expected):
    assert default_report_language(languages) == expected
    assert expected in REPORT_LANGUAGES


@pytest.mark.parametrize(
    ("language", "expected"),
    [
        ("deutsch", "Achtung: 4 von 9 Seite(n) enthalten keinen Text"),
        ("english", "Warning: 4 of 9 page(s) contain no text"),
    ],
)
def test_summary_warns_about_pages_without_text(tmp_path, weak_words, language, expected):
    output = tmp_path / "zusammenfassung.pdf"
    findings = Findings(page_count=9, pages_without_text=[1, 2, 3, 7])

    save_summary_as_pdf("scan.pdf", weak_words, findings, output, language=language)

    text = " ".join(read_pages(output))
    assert expected in text
    assert "1-3, 7." in text
