import random
import re

import pikepdf
import pypdfium2 as pdfium
import pytest
from pdf_helpers import read_annotations

from weakwords.config import DEFAULT_LANGUAGES, WEAK_WORDS_FILE
from weakwords.pdf_processor import (
    ANNOTATION_TITLE,
    DEFAULT_LIMITS,
    NO_MATCH,
    InputLimits,
    InputTooLargeError,
    UnreadablePdfError,
    _document_spellings,
    build_matcher,
    highlight_weak_words_in_pdf,
)
from weakwords.weak_words_loader import WeakWord, load_weak_words, normalize


def counts_by_term(weak_word_counts):
    return {word.term: count for word, count in weak_word_counts.items()}


def test_build_matcher_without_words():
    regex, lookup = build_matcher({})
    assert regex is NO_MATCH
    assert lookup == {}
    assert regex.search("oft") is None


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


@pytest.mark.parametrize(
    "text",
    [
        "Größer",
        "größer",
        "GRÖSSER",
        "grösser",
        "groesser",
        "GROESSER",
        "Groesser",
    ],
)
def test_matcher_finds_umlauts_sharp_s_and_transliteration(text):
    word = WeakWord("Größer", "Größer als was?", "Vergleich")
    regex, lookup = build_matcher({"Vergleich": [word]})
    match = regex.fullmatch(text)
    assert match
    assert lookup[normalize(match.group(0))] is word


def test_matcher_maps_transliterated_variants_to_their_term():
    words = {
        "Zeit": [WeakWord("Häufig", "Wie oft?", "Zeit", ("Häufige",))],
        "Bedienung": [WeakWord("Übersichtlich", "Woran gemessen?", "Bedienung")],
    }
    regex, lookup = build_matcher(words)
    found = [
        lookup[normalize(m.group(0))].term
        for m in regex.finditer(
            "Das ist haeufig und HÄUFIGE Fehler, aber uebersichtlich. Haeufigkeit nicht."
        )
    ]
    assert found == ["Häufig", "Häufig", "Übersichtlich"]


def reference_matcher(weak_words):
    """Die frühere, einfache Umsetzung: alle Schreibweisen als Alternativen."""
    spellings = {
        form
        for words in weak_words.values()
        for word in words
        for spelling in word.patterns
        for form in _document_spellings(spelling)
    }
    alternatives = (
        r"\s+".join(re.escape(part) for part in spelling.split())
        for spelling in sorted(spellings, key=len, reverse=True)
    )
    return re.compile(rf"(?<!\w)(?:{'|'.join(alternatives)})(?!\w)", re.IGNORECASE)


def test_trie_matcher_finds_the_same_as_simple_alternation():
    """Das Präfixbaum-Muster liefert dieselben Treffer wie die einfache Variante."""
    words = load_weak_words(WEAK_WORDS_FILE, list(DEFAULT_LANGUAGES))
    spellings = [s for entries in words.values() for word in entries for s in word.patterns]
    rng = random.Random(7)
    tokens = [*spellings, "Software", "oftmalig", "und", "the", ",", ".", "(", ")", "\r\n"]
    text = " ".join(
        rng.choice(spellings).upper() if rng.random() < 0.2 else rng.choice(tokens)
        for _ in range(20_000)
    )
    regex, _ = build_matcher(words)

    found = [match.span() for match in regex.finditer(text)]

    assert len(found) > 5_000
    assert found == [match.span() for match in reference_matcher(words).finditer(text)]


def test_matcher_keeps_first_entry_for_duplicate_spelling():
    first = WeakWord("Robust", "erster", "A")
    second = WeakWord("robust", "zweiter", "B")
    _, lookup = build_matcher({"A": [first], "B": [second]})
    assert lookup == {"robust": first}


def test_counts_words_and_categories(make_pdf, weak_words):
    pdf = make_pdf("Das ist oft einfach, usw.", "Oftmals (oft) einfach zu bedienen.")

    findings = highlight_weak_words_in_pdf(pdf, weak_words)

    category_counts, weak_word_counts = findings.category_counts, findings.weak_word_counts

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

    findings = highlight_weak_words_in_pdf(pdf, {}, output)

    category_counts, weak_word_counts = findings.category_counts, findings.weak_word_counts

    assert not category_counts
    assert not weak_word_counts
    assert read_annotations(output) == []


def test_invalid_pdf_raises(tmp_path, weak_words):
    broken = tmp_path / "kaputt.pdf"
    broken.write_text("kein PDF", encoding="utf-8")
    with pytest.raises(UnreadablePdfError, match="beschädigt oder kein PDF") as error:
        highlight_weak_words_in_pdf(broken, weak_words)
    assert isinstance(error.value.__cause__, pdfium.PdfiumError)


def encrypt(source, target, **options):
    with pikepdf.open(source) as pdf:
        pdf.save(target, encryption=pikepdf.Encryption(owner="besitzer", **options))
    return target


def test_password_protected_pdf_gives_clear_message(make_pdf, tmp_path, weak_words):
    locked = encrypt(make_pdf("Das ist oft so."), tmp_path / "passwort.pdf", user="geheim")
    with pytest.raises(UnreadablePdfError, match="mit einem Passwort geschützt"):
        highlight_weak_words_in_pdf(locked, weak_words, tmp_path / "markiert.pdf")
    assert not (tmp_path / "markiert.pdf").exists()


def test_encryption_and_permissions_are_kept(make_pdf, tmp_path, weak_words):
    protected = encrypt(
        make_pdf("Das ist oft so."),
        tmp_path / "geschuetzt.pdf",
        user="",
        allow=pikepdf.Permissions(extract=False),
    )
    output = tmp_path / "markiert.pdf"

    findings = highlight_weak_words_in_pdf(protected, weak_words, output)

    assert findings.marked
    assert [annotation.content for annotation in read_annotations(output)] == [
        "Oft: Wie oft genau?"
    ]
    with pikepdf.open(output) as pdf:
        assert pdf.is_encrypted
        assert not pdf.allow.extract


def test_pdf_that_forbids_comments_is_only_counted(make_pdf, tmp_path, weak_words, caplog):
    protected = encrypt(
        make_pdf("Das ist oft so."),
        tmp_path / "geschuetzt.pdf",
        user="",
        allow=pikepdf.Permissions(modify_annotation=False),
    )
    output = tmp_path / "markiert.pdf"

    findings = highlight_weak_words_in_pdf(protected, weak_words, output)

    assert findings.total == 1
    assert not findings.marked
    assert not output.exists()
    assert "verbieten Kommentare; es wird nur gezählt" in caplog.text


def test_pages_without_text_are_reported(make_pdf, tmp_path, weak_words, caplog):
    pdf = make_pdf("oft", "", "", "oft", "")

    findings = highlight_weak_words_in_pdf(pdf, weak_words)

    assert findings.page_count == 5
    assert findings.pages_without_text == [2, 3, 5]
    assert "3 von 5 Seite(n) ohne Text" in caplog.text


def test_limits_reject_too_many_pages(make_pdf, tmp_path, weak_words):
    pdf = make_pdf("oft", "oft", "oft")
    output = tmp_path / "markiert.pdf"

    with pytest.raises(InputTooLargeError, match="3 Seiten; erlaubt sind höchstens 2"):
        highlight_weak_words_in_pdf(pdf, weak_words, output, InputLimits(max_pages=2))

    assert not output.exists()
    unlimited = highlight_weak_words_in_pdf(pdf, weak_words, limits=InputLimits(0, 0))
    assert sum(unlimited.category_counts.values()) == 3


def test_limits_reject_too_large_file_before_opening(tmp_path, weak_words):
    big = tmp_path / "gross.pdf"
    big.write_bytes(b"%PDF-1.7\n" + b"0" * 1_100_000)  # kein gültiges PDF: wird nie geöffnet

    with pytest.raises(InputTooLargeError, match="1 MB groß; erlaubt sind höchstens 1 MB"):
        highlight_weak_words_in_pdf(big, weak_words, limits=InputLimits(max_megabytes=1))


def test_default_limits_match_mengengeruest():
    assert InputLimits(max_pages=500, max_megabytes=200) == DEFAULT_LIMITS
