"""Mengengerüst: prüft das Tool bei den festgelegten Höchstmengen.

Die Tests laufen nicht im normalen Testlauf, sondern gezielt mit
``pytest -m mengengeruest --no-cov`` (in der CI als eigener Job).

| Größe                                 | Höchstmenge |
| ------------------------------------- | ----------: |
| Seiten je Dokument                    |         500 |
| Markierungen je Dokument              |     100.000 |
| Treffer je Seite                      |       2.000 |
| PDF-Dateien je Lauf                   |         100 |
| Schreibweisen in der Weak-Words-Liste |      30.000 |

Geprüft wird jeweils, dass die Ergebnisse exakt stimmen (die erwartete
Trefferzahl wird unabhängig aus dem Text berechnet, aus dem das PDF erzeugt
wurde) und dass Laufzeit und Speicher unter den Grenzwerten bleiben. Die
Grenzwerte haben großzügigen Abstand zu den gemessenen Werten, damit langsamere
CI-Rechner sie nicht reißen; sie fangen grobe Verschlechterungen ab, etwa
quadratisches Laufzeitverhalten oder eine wieder linear mit der Wortliste
wachsende Suche.
"""

import json
import random
import string
import subprocess
import sys
import time
from collections import Counter
from pathlib import Path

import pikepdf
import pytest
from pdf_helpers import read_annotations, read_text
from reportlab.lib.pagesizes import A4
from reportlab.lib.utils import simpleSplit
from reportlab.pdfgen.canvas import Canvas

from weakwords.config import DEFAULT_LANGUAGES, WEAK_WORDS_FILE
from weakwords.pdf_processor import build_matcher, highlight_weak_words_in_pdf
from weakwords.processing import OutputOptions, find_pdf_files, process_files
from weakwords.summary_generator import save_summary_as_pdf
from weakwords.weak_words_loader import Findings, WeakWord, load_weak_words, normalize

pytestmark = pytest.mark.mengengeruest

ROOT = Path(__file__).resolve().parent.parent

MAX_PAGES = 500
MAX_ANNOTATIONS = 100_000
MAX_HITS_PER_PAGE = 2_000
MAX_FILES = 100
MAX_SPELLINGS = 30_000

# Grenzwerte (gemessen auf 4 Kernen: Zählen ~2 ms/Seite, Markieren ~40 ms/Seite,
# ~7,5 KB Speicher je Markierung, Muster für 30.000 Schreibweisen ~0,5 s).
COUNT_SECONDS_PER_PAGE = 0.05
MARK_SECONDS_PER_PAGE = 0.25
MEMORY_PER_ANNOTATION = 12 * 1024
MEMORY_BASE = 150 * 1024 * 1024
BUILD_MATCHER_SECONDS = 5.0
SEARCH_SECONDS_PER_PAGE = 0.02

# fmt: off
FILLER = [
    "das", "die", "der", "und", "ist", "mit", "für", "ein", "eine", "im", "zu", "von",
    "the", "and", "of", "to", "in", "is", "for", "on", "system", "daten", "projekt",
    "software", "stoff", "wert", "schnittstelle", "bericht", "anforderung",
]
# fmt: on


@pytest.fixture(scope="module")
def bundled_words():
    return load_weak_words(WEAK_WORDS_FILE, list(DEFAULT_LANGUAGES))


def write_pdf(path, pages, font_size=8):
    """Schreibt Seiten (je eine Liste von Zeilen) als PDF."""
    height = A4[1]
    canvas = Canvas(str(path), pagesize=A4)
    line_height = font_size * 1.2
    for lines in pages:
        assert len(lines) * line_height < height - 40, "Seite zu voll"
        canvas.setFont("Helvetica", font_size)
        for number, line in enumerate(lines):
            canvas.drawString(20, height - 20 - (number + 1) * line_height, line)
        canvas.showPage()
    canvas.save()


def random_pages(words, pages, *, seed, hit_share=0.25, lines_per_page=70, font_size=8):
    """Zufällige Seiten aus Schreibweisen der Liste und Füllwörtern."""
    rng = random.Random(seed)
    spellings = sorted({s for entries in words.values() for w in entries for s in w.patterns})
    width = A4[0] - 40
    result = []
    for _ in range(pages):
        tokens = [
            rng.choice(spellings) if rng.random() < hit_share else rng.choice(FILLER)
            for _ in range(lines_per_page * 12)
        ]
        lines = simpleSplit(" ".join(tokens), "Helvetica", font_size, width)
        result.append(lines[:lines_per_page])
    return result


def expected_counts(words, pages):
    """Erwartete Treffer je Begriff, berechnet aus dem Quelltext statt aus dem PDF."""
    regex, lookup = build_matcher(words)
    counts = Counter()
    for lines in pages:
        for match in regex.finditer("\n".join(lines)):
            counts[lookup[normalize(match.group(0))]] += 1
    return counts


@pytest.fixture(scope="module")
def large_document(tmp_path_factory, bundled_words):
    pages = random_pages(bundled_words, MAX_PAGES, seed=1, hit_share=0.21)
    path = tmp_path_factory.mktemp("gross") / "gross.pdf"
    write_pdf(path, pages)
    return path, expected_counts(bundled_words, pages)


def test_filler_words_are_not_weak_words(bundled_words):
    """Sonst stimmten die erwarteten Trefferzahlen der Testdokumente nicht."""
    regex, _ = build_matcher(bundled_words)
    assert [word for word in FILLER if regex.fullmatch(word)] == []


def test_large_document_counts_exactly(large_document, bundled_words):
    path, expected = large_document
    assert 0.8 * MAX_ANNOTATIONS < sum(expected.values()) <= MAX_ANNOTATIONS

    start = time.perf_counter()
    findings = highlight_weak_words_in_pdf(path, bundled_words)
    category_counts, weak_word_counts = findings.category_counts, findings.weak_word_counts
    seconds = time.perf_counter() - start

    assert weak_word_counts == expected
    assert sum(category_counts.values()) == sum(expected.values())
    assert seconds < COUNT_SECONDS_PER_PAGE * MAX_PAGES


MARK_SCRIPT = """
import json, resource, sys, time
from weakwords.config import DEFAULT_LANGUAGES, WEAK_WORDS_FILE
from weakwords.pdf_processor import highlight_weak_words_in_pdf
from weakwords.weak_words_loader import load_weak_words
words = load_weak_words(WEAK_WORDS_FILE, list(DEFAULT_LANGUAGES))
start = time.perf_counter()
counts = highlight_weak_words_in_pdf(sys.argv[1], words, sys.argv[2]).weak_word_counts
print(json.dumps({
    "seconds": time.perf_counter() - start,
    "annotations": sum(counts.values()),
    "peak_bytes": resource.getrusage(resource.RUSAGE_SELF).ru_maxrss * 1024,
}))
"""


def test_large_document_marking_time_memory_and_output(large_document, tmp_path):
    path, expected = large_document
    output = tmp_path / "markiert.pdf"

    # Eigener Prozess, damit der Spitzenspeicher nur diesen Lauf misst.
    result = subprocess.run(
        [sys.executable, "-c", MARK_SCRIPT, str(path), str(output)],
        capture_output=True,
        text=True,
        check=True,
        cwd=ROOT,
    )
    stats = json.loads(result.stdout)

    annotations = sum(expected.values())
    assert stats["annotations"] == annotations
    assert stats["seconds"] < MARK_SECONDS_PER_PAGE * MAX_PAGES
    assert stats["peak_bytes"] < MEMORY_BASE + MEMORY_PER_ANNOTATION * annotations

    with pikepdf.open(output) as document:
        assert document.check_pdf_syntax() == []
        assert len(document.pages) == MAX_PAGES
        assert sum(len(page.obj.get("/Annots", [])) for page in document.pages) == annotations
    # Stichprobe: Unter den Markierungen der ersten Seiten liegt der Begriff.
    regex, _ = build_matcher(load_weak_words(WEAK_WORDS_FILE, list(DEFAULT_LANGUAGES)))
    sample = [a for a in read_annotations(output) if a.page < 3]
    assert sample
    for annotation in sample:
        assert regex.fullmatch(" ".join(annotation.marked_text)), annotation


def test_summary_for_large_document_lists_every_term(large_document, bundled_words, tmp_path):
    path, expected = large_document
    categories = Counter()
    for word, count in expected.items():
        categories[word.category] += count
    output = tmp_path / "zusammenfassung.pdf"

    save_summary_as_pdf(path, bundled_words, Findings(categories, expected), output)

    text = " ".join(read_text(output))
    assert f"Gefundene Weak-Words insgesamt: {sum(expected.values())}" in text
    for word, count in expected.items():
        assert f"{word.term}: {count}" in text


def test_many_hits_on_one_page(tmp_path, bundled_words):
    oft = next(w for entries in bundled_words.values() for w in entries if w.term == "Oft")
    line = "oft, " * 25
    pages = [[line.strip()] * (MAX_HITS_PER_PAGE // 25)]
    path = tmp_path / "dicht.pdf"
    write_pdf(path, pages, font_size=4)
    output = tmp_path / "markiert.pdf"

    counts = highlight_weak_words_in_pdf(path, bundled_words, output).weak_word_counts

    assert counts == {oft: MAX_HITS_PER_PAGE}
    annotations = read_annotations(output)
    assert len(annotations) == MAX_HITS_PER_PAGE
    assert {tuple(a.marked_text) for a in annotations} == {("oft",)}
    # Alle Markierungen haben dieselbe Form und teilen sich wenige Ströme.
    assert len({a.appearance for a in annotations}) <= 3


def test_many_files_in_one_run(tmp_path, bundled_words):
    input_dir = tmp_path / "input"
    input_dir.mkdir()
    expected = {}
    for number in range(MAX_FILES):
        pages = random_pages(bundled_words, 2, seed=number, lines_per_page=20)
        write_pdf(input_dir / f"datei_{number:03}.pdf", pages)
        expected[f"datei_{number:03}"] = sum(expected_counts(bundled_words, pages).values())
    output_dir = tmp_path / "output"

    options = OutputOptions(output_dir, ("english", "deutsch"))
    result = process_files(find_pdf_files(input_dir), bundled_words, options)

    assert result == (MAX_FILES, 0)
    assert len(list(output_dir.iterdir())) == 2 * MAX_FILES
    for stem, total in expected.items():
        summary = read_text(output_dir / f"{stem}_weak_words_findings_english_deutsch.pdf")
        assert f"Gefundene Weak-Words insgesamt: {total}" in summary[0]


def test_large_word_list(tmp_path, bundled_words):
    rng = random.Random(3)
    synthetic = {
        "".join(rng.choices(string.ascii_lowercase, k=rng.randint(6, 14)))
        for _ in range(MAX_SPELLINGS)
    }
    words = dict(bundled_words)
    words["Synthetisch"] = [WeakWord(term, "Testbegriff", "Synthetisch") for term in synthetic]

    start = time.perf_counter()
    _, lookup = build_matcher(words)
    build_seconds = time.perf_counter() - start

    assert len(lookup) > MAX_SPELLINGS
    assert build_seconds < BUILD_MATCHER_SECONDS

    pages = random_pages(words, 20, seed=4)
    path = tmp_path / "liste.pdf"
    write_pdf(path, pages)
    expected = expected_counts(words, pages)
    assert sum(c for w, c in expected.items() if w.category == "Synthetisch") > 100

    start = time.perf_counter()
    counts = highlight_weak_words_in_pdf(path, words).weak_word_counts
    seconds = time.perf_counter() - start

    assert counts == expected
    assert seconds < SEARCH_SECONDS_PER_PAGE * len(pages) + COUNT_SECONDS_PER_PAGE * len(pages)
