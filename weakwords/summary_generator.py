"""Erstellt eine PDF-Zusammenfassung der Weak-Words-Analyse (mit reportlab).

Die Zusammenfassung gibt es auf Deutsch und Englisch (``REPORT_TEXTS``).
"""

from collections.abc import Iterable
from pathlib import Path

from reportlab.lib.pagesizes import A4
from reportlab.pdfbase.pdfmetrics import stringWidth
from reportlab.pdfgen.canvas import Canvas

from weakwords.config import logger
from weakwords.weak_words_loader import Findings, WeakWords

PAGE_MARGIN = 50
FONT = "Helvetica"
FONT_BOLD = "Helvetica-Bold"
# Die PDF-Standardschriften kennen nur die Zeichen der Kodierung WinAnsi (cp1252).
FONT_ENCODING = "cp1252"

REPORT_TEXTS = {
    "deutsch": {
        "title": "Weak-Words Analyse für {name}",
        "heading": "Zusammenfassung der Weak-Words Analyse für {name}",
        "total": "Gefundene Weak-Words insgesamt: {count}",
        "category": "Kategorie: {category} - {count} Vorkommen",
        "comment": "Beschreibung: {comment}",
        "no_text": "Achtung: {count} von {pages} Seite(n) enthalten keinen Text (z. B. gescannt) "
        "und wurden nicht geprüft: Seite {numbers}.",
    },
    "english": {
        "title": "Weak words analysis for {name}",
        "heading": "Summary of the weak words analysis for {name}",
        "total": "Weak words found in total: {count}",
        "category": "Category: {category} - occurrences: {count}",
        "comment": "Description: {comment}",
        "no_text": "Warning: {count} of {pages} page(s) contain no text (e.g. scanned) "
        "and were not checked: page {numbers}.",
    },
}
REPORT_LANGUAGES = tuple(REPORT_TEXTS)


def _page_ranges(pages: list[int]) -> str:
    """Fasst Seitennummern zusammen: [1, 2, 3, 7] -> "1-3, 7"."""
    ranges: list[list[int]] = []
    for page in pages:
        if ranges and page == ranges[-1][1] + 1:
            ranges[-1][1] = page
        else:
            ranges.append([page, page])
    return ", ".join(str(a) if a == b else f"{a}-{b}" for a, b in ranges)


def default_report_language(languages: Iterable[str]) -> str:
    """Wählt die Berichtssprache passend zu den Sprachen der Wortliste.

    Deutsch, sobald deutsche Weak-Words geprüft werden, sonst Englisch.
    """
    return "deutsch" if "deutsch" in languages else "english"


def wrap_text(text: str, fontname: str, fontsize: float, max_width: float) -> list[str]:
    """Bricht Text so um, dass keine Zeile breiter als ``max_width`` wird.

    Ein einzelnes Wort, das allein zu breit ist, bleibt ungeteilt.
    """
    lines = []
    current = ""
    for word in text.split():
        candidate = f"{current} {word}".strip()
        if current and stringWidth(candidate, fontname, fontsize) > max_width:
            lines.append(current)
            current = word
        else:
            current = candidate
    lines.append(current)
    return lines


class _SummaryWriter:
    """Schreibt Zeilen fortlaufend von oben nach unten und bricht Seiten um."""

    def __init__(self, canvas: Canvas) -> None:
        self.canvas = canvas
        self.width, self.height = A4
        self.y = self.height - PAGE_MARGIN

    def write(
        self,
        text: str,
        indent: float = 0,
        fontsize: float = 8,
        fontname: str = FONT,
        space_before: float = 0,
    ) -> None:
        text = text.encode(FONT_ENCODING, "replace").decode(FONT_ENCODING)
        x = PAGE_MARGIN + indent
        line_height = fontsize * 1.4
        self.y -= space_before
        for line in wrap_text(text, fontname, fontsize, self.width - PAGE_MARGIN - x):
            if self.y - line_height < PAGE_MARGIN:
                self.canvas.showPage()
                self.y = self.height - PAGE_MARGIN
            self.y -= line_height
            self.canvas.setFont(fontname, fontsize)
            self.canvas.drawString(x, self.y, line)


def save_summary_as_pdf(
    input_file: str | Path,
    weak_words: WeakWords,
    findings: Findings,
    output_file: str | Path,
    *,
    language: str = "deutsch",
) -> None:
    """Speichert die Zusammenfassung der Weak-Words-Analyse als PDF.

    Je Kategorie werden die gefundenen Begriffe absteigend nach Häufigkeit mit
    ihrem Kommentar aufgelistet. ``language`` ist eine der ``REPORT_LANGUAGES``.
    """
    logger.debug("Erstelle Zusammenfassung für: %s", input_file)
    if language not in REPORT_TEXTS:
        raise ValueError(
            f"Unbekannte Berichtssprache '{language}' (möglich: {', '.join(REPORT_LANGUAGES)})."
        )
    texts = REPORT_TEXTS[language]
    category_counts, weak_word_counts = findings.category_counts, findings.weak_word_counts
    name = Path(input_file).name

    canvas = Canvas(str(output_file), pagesize=A4, invariant=True)
    canvas.setTitle(texts["title"].format(name=name))
    writer = _SummaryWriter(canvas)
    writer.write(texts["heading"].format(name=name), fontsize=12, fontname=FONT_BOLD)
    writer.write(texts["total"].format(count=findings.total), fontsize=9, space_before=6)
    if findings.pages_without_text:
        writer.write(
            texts["no_text"].format(
                count=len(findings.pages_without_text),
                pages=findings.page_count,
                numbers=_page_ranges(findings.pages_without_text),
            ),
            fontsize=9,
            fontname=FONT_BOLD,
            space_before=6,
        )

    for category, words in weak_words.items():
        category_total = category_counts.get(category, 0)
        if category_total <= 0:
            continue
        writer.write(
            texts["category"].format(category=category, count=category_total),
            fontsize=9,
            fontname=FONT_BOLD,
            space_before=10,
        )
        found = [word for word in words if weak_word_counts.get(word, 0) > 0]
        for word in sorted(found, key=lambda w: weak_word_counts[w], reverse=True):
            writer.write(f"{word.term}: {weak_word_counts[word]}", indent=10, space_before=4)
            writer.write(texts["comment"].format(comment=word.comment), indent=20, fontsize=7)

    canvas.save()
    logger.debug("Zusammenfassung geschrieben: %s", output_file)
