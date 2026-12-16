import pymupdf
import pytest

from weakwords.pdf_processor import build_matcher, highlight_weak_words_in_pdf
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

    with pymupdf.open(output) as document:
        page = document[0]
        annotations = list(page.annots())
        assert [a.info["content"] for a in annotations] == [
            "Oft: Wie oft genau?",
            "Oft: Wie oft genau?",
            "Einfach zu bedienen: Woran gemessen?",
        ]
        assert {a.type[1] for a in annotations} == {"Highlight"}
        # "Software" enthält "oft", darf aber nicht markiert werden.
        software = page.search_for("Software")[0]
        assert not any(a.rect.intersects(software) for a in annotations)
        # Das Komma hinter "oft," gehört nicht zur Markierung.
        token = next(w for w in page.get_text("words") if w[4] == "oft,")
        assert max(x for x, _ in annotations[0].vertices) < token[2] - 1
        # Der mehrteilige Begriff wird als eine Markierung über drei Wörter gesetzt.
        assert len(annotations[2].vertices) == 12


def test_marks_whole_token_if_fragment_is_not_found(make_pdf, weak_words, tmp_path, monkeypatch):
    pdf = make_pdf("Das ist (oft) so.")
    output = tmp_path / "markiert.pdf"
    monkeypatch.setattr(pymupdf.Page, "search_for", lambda *args, **kwargs: [])

    highlight_weak_words_in_pdf(pdf, weak_words, output)

    with pymupdf.open(output) as document:
        page = document[0]
        token = next(w for w in page.get_text("words") if w[4] == "(oft)")
        (annotation,) = page.annots()
        assert annotation.rect.contains(pymupdf.Rect(token[:4]))
        assert min(x for x, _ in annotation.vertices) == pytest.approx(token[0])


def test_empty_word_list_finds_nothing(make_pdf, tmp_path):
    pdf = make_pdf("Das ist oft so.")
    output = tmp_path / "markiert.pdf"

    category_counts, weak_word_counts = highlight_weak_words_in_pdf(pdf, {}, output)

    assert not category_counts
    assert not weak_word_counts
    assert output.is_file()


def test_invalid_pdf_raises(tmp_path, weak_words):
    broken = tmp_path / "kaputt.pdf"
    broken.write_text("kein PDF", encoding="utf-8")
    with pytest.raises(pymupdf.FileDataError):
        highlight_weak_words_in_pdf(broken, weak_words)
