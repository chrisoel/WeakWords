"""Sucht Weak-Words in PDF-Dokumenten, zählt und markiert sie."""

import re
from collections import Counter

import pymupdf

from weakwords.config import logger
from weakwords.weak_words_loader import normalize


def build_matcher(weak_words):
    """Erzeugt einen regulären Ausdruck für alle Begriffe samt Nachschlagetabelle.

    Längere Begriffe stehen vorn, damit z. B. "Einfach zu bedienen" Vorrang vor
    "Einfach" hat und jede Textstelle nur einmal gezählt wird. Die Begriffe
    müssen als ganze Wörter vorkommen; Leerraum darf beliebig (auch als
    Zeilenumbruch) auftreten.
    """
    lookup = {}
    for words in weak_words.values():
        for word in words:
            for pattern in word.patterns:
                lookup.setdefault(normalize(pattern), word)

    if not lookup:
        return None, lookup

    alternatives = (
        r"\s+".join(re.escape(part) for part in pattern.split())
        for pattern in sorted(lookup, key=len, reverse=True)
    )
    regex = re.compile(rf"(?<!\w)(?:{'|'.join(alternatives)})(?!\w)", re.IGNORECASE)
    return regex, lookup


def _page_text(page):
    """Liefert den Seitentext sowie Position und Rechteck jedes Wortes."""
    parts = []
    spans = []
    offset = 0
    for x0, y0, x1, y1, token, *_ in page.get_text("words"):
        spans.append((offset, offset + len(token), pymupdf.Rect(x0, y0, x1, y1)))
        parts.append(token)
        offset += len(token) + 1
    return " ".join(parts), spans


def _match_rects(page, text, spans, start, end):
    """Bestimmt die Rechtecke, die einen Treffer im Seitentext abdecken."""
    rects = []
    for token_start, token_end, rect in spans:
        if token_end <= start or token_start >= end:
            continue
        if start <= token_start and token_end <= end:
            rects.append(rect)
            continue
        # Der Treffer deckt das Wort nur teilweise ab (z. B. "oft," oder
        # "(etwa)"): Satzzeichen möglichst nicht mitmarkieren.
        fragment = text[max(start, token_start) : min(end, token_end)]
        rects.extend(page.search_for(fragment, clip=rect) or [rect])
    return rects


def highlight_weak_words_in_pdf(input_file, weak_words, output_file=None):
    """Zählt die Weak-Words in einem PDF und markiert sie optional.

    Ist ``output_file`` angegeben, werden die Fundstellen hervorgehoben, mit dem
    Kommentar des Begriffs versehen und das Ergebnis dort gespeichert.

    Gibt ``(category_counts, weak_word_counts)`` zurück: die Treffer je
    Kategorie und je ``WeakWord``.
    """
    logger.debug("Verarbeite PDF: %s", input_file)
    regex, lookup = build_matcher(weak_words)
    weak_word_counts = Counter()
    category_counts = Counter()

    with pymupdf.open(input_file) as pdf_document:
        for page in pdf_document if regex else ():
            text, spans = _page_text(page)
            for match in regex.finditer(text):
                word = lookup[normalize(match.group(0))]
                weak_word_counts[word] += 1
                category_counts[word.category] += 1
                if output_file is not None:
                    rects = _match_rects(page, text, spans, *match.span())
                    annotation = page.add_highlight_annot(rects)
                    annotation.set_info(title="Weak-Words", content=f"{word.term}: {word.comment}")
                    annotation.update()

        if output_file is not None:
            pdf_document.save(output_file)
            logger.info("Weak-Words wurden markiert: %s", output_file)

    return category_counts, weak_word_counts
