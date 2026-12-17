import pikepdf
import pypdfium2 as pdfium
import pytest
from pdf_helpers import read_annotations

from weakwords.pdf_processor import (
    ANNOTATION_TITLE,
    build_matcher,
    highlight_weak_words_in_pdf,
)
from weakwords.weak_words_loader import WeakWord


def counts_by_term(weak_word_counts):
    return {word.term: count for word, count in weak_word_counts.items()}


def test_build_matcher_without_words():
    assert build_matcher({}) == (None, {})


def test_matcher_requires_whole_words(weak_words):
    regex, _ = build_matcher(weak_words)
    assert regex.findall("Software, oft. OFTMALS; Stoff oftmalig usw.") == [
        "oft",
        "OFTMALS",
        "usw.",
    ]


def test_matcher_prefers_longest_term_and_allows_line_breaks(weak_words):
    regex, lookup = build_matcher(weak_words)
    matches = [match.group(0) for match in regex.finditer("einfach zu\nbedienen und einfach")]
    assert matches == ["einfach zu\nbedienen", "einfach"]
    assert lookup["einfach zu bedienen"].term == "Einfach zu bedienen"


def test_matcher_keeps_first_entry_for_duplicate_spelling():
    first = WeakWord("Robust", "erster", "A")
    second = WeakWord("robust", "zweiter", "B")
    _, lookup = build_matcher({"A": [first], "B": [second]})
    assert lookup == {"robust": first}


def test_counts_words_and_categories(make_pdf, weak_words):
    pdf = make_pdf("Das ist oft einfach, usw.", "Oftmals (oft) einfach zu bedienen.")

    category_counts, weak_word_counts = highlight_weak_words_in_pdf(pdf, weak_words)

    assert counts_by_term(weak_word_counts) == {
        "Oft": 3,
        "Usw.": 1,
        "Einfach": 1,
        "Einfach zu bedienen": 1,
    }
    assert category_counts == {"Menge": 4, "Bedienung": 2}


def test_no_output_without_output_file(make_pdf, weak_words, tmp_path):
    pdf = make_pdf("Das ist oft so.")
    highlight_weak_words_in_pdf(pdf, weak_words)
    assert [path.name for path in tmp_path.iterdir()] == [pdf.name]


def test_marks_each_match_once_with_comment(make_pdf, weak_words, tmp_path):
    pdf = make_pdf("Software ist oft, oft einfach zu bedienen.")
    output = tmp_path / "markiert.pdf"

    highlight_weak_words_in_pdf(pdf, weak_words, output)

    annotations = read_annotations(output)
    assert [a.content for a in annotations] == [
        "Oft: Wie oft genau?",
        "Oft: Wie oft genau?",
        "Einfach zu bedienen: Woran gemessen?",
    ]
    assert {(a.subtype, a.title) for a in annotations} == {("/Highlight", ANNOTATION_TITLE)}
    # Markiert ist genau der Begriff: nicht "oft" in "Software", kein Komma.
    assert [a.marked_text for a in annotations] == [["oft"], ["oft"], ["einfach zu bedienen"]]


def test_term_across_line_break_gets_one_rect_per_line(make_pdf, weak_words, tmp_path):
    pdf = make_pdf("Das ist einfach zu\nbedienen und (oft) gut.")
    output = tmp_path / "markiert.pdf"

    highlight_weak_words_in_pdf(pdf, weak_words, output)

    first, second = read_annotations(output)
    assert first.content.startswith("Einfach zu bedienen:")
    assert first.marked_text == ["einfach zu", "bedienen"]
    assert second.marked_text == ["oft"]


def test_annotations_are_valid_and_drawn(make_pdf, weak_words, tmp_path):
    pdf = make_pdf("oft oft usw.", "oft")
    output = tmp_path / "markiert.pdf"

    highlight_weak_words_in_pdf(pdf, weak_words, output)

    with pikepdf.open(output) as document:
        assert document.check_pdf_syntax() == []
        for page in document.pages:
            for annotation in page.obj.Annots:
                assert annotation.is_indirect
                assert annotation.P.objgen == page.obj.objgen
                appearance = annotation.AP.N
                assert str(appearance.Subtype) == "/Form"
                assert str(appearance.Resources.ExtGState.GS0.BM) == "/Multiply"
    # Gleich große Markierungen teilen sich einen Darstellungsstrom.
    annotations = read_annotations(output)
    assert len({a.appearance for a in annotations if a.content.startswith("Oft")}) == 1
    assert len({a.appearance for a in annotations}) == 2


def test_keeps_existing_annotations(make_pdf, weak_words, tmp_path):
    pdf = make_pdf("Das ist oft so.")
    with pikepdf.open(pdf, allow_overwriting_input=True) as document:
        note = pikepdf.Dictionary(
            Type=pikepdf.Name.Annot,
            Subtype=pikepdf.Name.Text,
            Rect=[10, 10, 20, 20],
            Contents=pikepdf.String("Vorhandene Notiz"),
        )
        document.pages[0].obj.Annots = pikepdf.Array([document.make_indirect(note)])
        document.save(pdf)
    output = tmp_path / "markiert.pdf"

    highlight_weak_words_in_pdf(pdf, weak_words, output)

    assert [(a.subtype, a.content) for a in read_annotations(output)] == [
        ("/Text", "Vorhandene Notiz"),
        ("/Highlight", "Oft: Wie oft genau?"),
    ]


def test_empty_word_list_finds_nothing(make_pdf, tmp_path):
    pdf = make_pdf("Das ist oft so.")
    output = tmp_path / "markiert.pdf"

    category_counts, weak_word_counts = highlight_weak_words_in_pdf(pdf, {}, output)

    assert not category_counts
    assert not weak_word_counts
    assert read_annotations(output) == []


def test_invalid_pdf_raises(tmp_path, weak_words):
    broken = tmp_path / "kaputt.pdf"
    broken.write_text("kein PDF", encoding="utf-8")
    with pytest.raises(pdfium.PdfiumError):
        highlight_weak_words_in_pdf(broken, weak_words)
