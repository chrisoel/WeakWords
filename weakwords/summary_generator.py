"""Erstellt eine PDF-Zusammenfassung der Weak-Words-Analyse (mit reportlab)."""

from pathlib import Path

from reportlab.lib.pagesizes import A4
from reportlab.pdfbase.pdfmetrics import stringWidth
from reportlab.pdfgen.canvas import Canvas

from weakwords.config import logger

PAGE_MARGIN = 50
FONT = "Helvetica"
FONT_BOLD = "Helvetica-Bold"
# Die PDF-Standardschriften kennen nur die Zeichen der Kodierung WinAnsi (cp1252).
FONT_ENCODING = "cp1252"


def wrap_text(text, fontname, fontsize, max_width):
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

    def __init__(self, canvas):
        self.canvas = canvas
        self.width, self.height = A4
        self.y = self.height - PAGE_MARGIN

    def write(self, text, indent=0, fontsize=8, fontname=FONT, space_before=0):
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


def save_summary_as_pdf(input_file, weak_words, category_counts, weak_word_counts, output_file):
    """Speichert die Zusammenfassung der Weak-Words-Analyse als PDF.

    Je Kategorie werden die gefundenen Begriffe absteigend nach Häufigkeit mit
    ihrem Kommentar aufgelistet.
    """
    logger.debug("Erstelle Zusammenfassung für: %s", input_file)

    canvas = Canvas(str(output_file), pagesize=A4, invariant=True)
    canvas.setTitle(f"Weak-Words Analyse für {Path(input_file).name}")
    writer = _SummaryWriter(canvas)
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

    canvas.save()
    logger.info("Zusammenfassung gespeichert: %s", output_file)
