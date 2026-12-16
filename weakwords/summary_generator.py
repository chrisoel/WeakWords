"""Erstellt eine PDF-Zusammenfassung der Weak-Words-Analyse."""

from pathlib import Path

import pymupdf

from weakwords.config import logger

PAGE_MARGIN = 50
PAGE_BOTTOM = 790
FONT = "helv"
FONT_BOLD = "hebo"


def wrap_text(text, fontname, fontsize, max_width):
    """Bricht Text so um, dass keine Zeile breiter als ``max_width`` wird."""
    lines = []
    current = ""
    for word in text.split():
        candidate = f"{current} {word}".strip()
        if current and pymupdf.get_text_length(candidate, fontname, fontsize) > max_width:
            lines.append(current)
            current = word
        else:
            current = candidate
    lines.append(current)
    return lines


class _SummaryWriter:
    """Schreibt Zeilen fortlaufend in ein PDF und bricht Seiten automatisch um."""

    def __init__(self, pdf_document):
        self.pdf_document = pdf_document
        self.page = None
        self.y = PAGE_BOTTOM

    def write(self, text, indent=0, fontsize=8, fontname=FONT, space_before=0):
        # Die Standardschriften decken nur Latin-1 ab.
        text = text.encode("latin-1", "replace").decode("latin-1")
        x = PAGE_MARGIN + indent
        line_height = fontsize * 1.4
        self.y += space_before
        for line in wrap_text(text, fontname, fontsize, self.max_x - x):
            if self.page is None or self.y + line_height > PAGE_BOTTOM:
                self.page = self.pdf_document.new_page()
                self.y = PAGE_MARGIN
            self.y += line_height
            self.page.insert_text((x, self.y), line, fontsize=fontsize, fontname=fontname)

    @property
    def max_x(self):
        width = self.page.rect.width if self.page is not None else pymupdf.paper_size("a4")[0]
        return width - PAGE_MARGIN


def save_summary_as_pdf(input_file, weak_words, category_counts, weak_word_counts, output_file):
    """Speichert die Zusammenfassung der Weak-Words-Analyse als PDF.

    Je Kategorie werden die gefundenen Begriffe absteigend nach Häufigkeit mit
    ihrem Kommentar aufgelistet.
    """
    logger.debug("Erstelle Zusammenfassung für: %s", input_file)

    with pymupdf.open() as pdf_document:
        writer = _SummaryWriter(pdf_document)
        writer.write(
            f"Zusammenfassung der Weak-Words Analyse für {Path(input_file).name}",
            fontsize=12,
            fontname=FONT_BOLD,
        )
        writer.write(
            f"Gefundene Weak-Words insgesamt: {sum(category_counts.values())}",
            fontsize=9,
            space_before=6,
        )

        for category, words in weak_words.items():
            category_total = category_counts.get(category, 0)
            if category_total <= 0:
                continue
            writer.write(
                f"Kategorie: {category} - {category_total} Vorkommen",
                fontsize=9,
                fontname=FONT_BOLD,
                space_before=10,
            )
            found = [word for word in words if weak_word_counts.get(word, 0) > 0]
            for word in sorted(found, key=lambda w: weak_word_counts[w], reverse=True):
                writer.write(f"{word.term}: {weak_word_counts[word]}", indent=10, space_before=4)
                writer.write(f"Beschreibung: {word.comment}", indent=20, fontsize=7)

        pdf_document.save(output_file)

    logger.info("Zusammenfassung gespeichert: %s", output_file)
