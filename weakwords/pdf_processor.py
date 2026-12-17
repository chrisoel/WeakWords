"""Sucht Weak-Words in PDF-Dokumenten, zählt und markiert sie.

Text und Zeichenpositionen liest pypdfium2 (PDFium), die Markierungen schreibt
pikepdf (qpdf).
"""

import re
from collections.abc import Iterable, Sequence
from contextlib import nullcontext
from pathlib import Path
from typing import NamedTuple

import pikepdf
import pypdfium2 as pdfium
from pikepdf import Array, Dictionary, Name, Stream, String

from weakwords.config import logger
from weakwords.weak_words_loader import TRANSLITERATION, Findings, WeakWord, WeakWords, normalize

Rect = tuple[float, float, float, float]

ANNOTATION_TITLE = "Weak-Words"
HIGHLIGHT_COLOR = (1, 1, 0)
# Zeichen gelten als eine Zeile, wenn ihre Unterkanten höchstens so weit
# auseinanderliegen (in Punkt).
SAME_LINE_TOLERANCE = 1.0


class InputLimits(NamedTuple):
    """Höchstgrenzen für ein Eingabe-PDF; 0 heißt unbegrenzt.

    Sie schützen vor Dateien, die übermäßig viel Speicher oder Zeit kosten
    würden (versehentlich oder absichtlich). Die Standardwerte entsprechen dem
    getesteten Mengengerüst (tests/test_mengengeruest.py).
    """

    max_pages: int = 500
    max_megabytes: int = 200


DEFAULT_LIMITS = InputLimits()


class PdfInputError(ValueError):
    """Das PDF kann nicht verarbeitet werden; die Meldung nennt den Grund."""


class InputTooLargeError(PdfInputError):
    """Das PDF überschreitet eine der ``InputLimits``."""


class UnreadablePdfError(PdfInputError):
    """Das PDF ist beschädigt, kein PDF oder mit einem Passwort geschützt."""


def _open_document(input_file: str | Path) -> pdfium.PdfDocument:
    try:
        return pdfium.PdfDocument(input_file)
    except pdfium.PdfiumError as error:
        if getattr(error, "err_code", None) == pdfium.raw.FPDF_ERR_PASSWORD:
            raise UnreadablePdfError(
                "Das PDF ist mit einem Passwort geschützt; bitte eine ungeschützte Fassung "
                "verwenden."
            ) from error
        raise UnreadablePdfError(
            f"Das PDF kann nicht gelesen werden (beschädigt oder kein PDF): {error}"
        ) from error


def _check_size(input_file: str | Path, limits: InputLimits) -> None:
    megabytes = Path(input_file).stat().st_size / 1_000_000
    if limits.max_megabytes and megabytes > limits.max_megabytes:
        raise InputTooLargeError(
            f"Die Datei ist {megabytes:.0f} MB groß; erlaubt sind höchstens "
            f"{limits.max_megabytes} MB (Grenze änderbar)."
        )


def _check_pages(page_count: int, limits: InputLimits) -> None:
    if limits.max_pages and page_count > limits.max_pages:
        raise InputTooLargeError(
            f"Das PDF hat {page_count} Seiten; erlaubt sind höchstens "
            f"{limits.max_pages} Seiten (Grenze änderbar)."
        )


# Ausdruck, der nie passt: für eine leere Wortliste.
NO_MATCH = re.compile(r"(?!)")


class _Node(dict[str, "_Node"]):
    """Knoten des Präfixbaums: Zeichen -> Folgeknoten."""


def _trie_pattern(spellings: Iterable[str]) -> str:
    """Baut aus Schreibweisen einen regulären Ausdruck in Form eines Präfixbaums.

    Gemeinsame Anfänge werden zusammengefasst ("oft" und "oftmals" ergibt
    ``oft(?:mals)?``). Dadurch prüft die Suche an jeder Textstelle nur die
    Zweige, die zum nächsten Zeichen passen, statt jede Schreibweise einzeln;
    die Laufzeit hängt kaum noch von der Größe der Wortliste ab. Leerzeichen
    stehen für beliebigen Leerraum, auch Zeilenumbrüche.
    """
    end = ""  # Schlüssel für "hier endet eine Schreibweise"; Zeichen sind nie leer
    trie = _Node()
    for spelling in spellings:
        node = trie
        for char in spelling:
            node = node.setdefault(char, _Node())
        node[end] = _Node()

    def pattern(node: _Node) -> str:
        branches = [
            (r"\s+" if char == " " else re.escape(char)) + pattern(child)
            for char, child in sorted(node.items())
            if char != end
        ]
        if not branches:
            return ""
        body = branches[0] if len(branches) == 1 else f"(?:{'|'.join(branches)})"
        if end in node:
            # Gierig: die längere Schreibweise hat Vorrang vor der kürzeren.
            return f"(?:{body})?"
        return body

    return pattern(trie)


def _document_spellings(spelling: str) -> set[str]:
    """Die Formen, in denen eine Schreibweise im Dokument stehen kann.

    Neben der Schreibweise selbst sind das die Ersatzschreibung der Umlaute
    ("häufig" -> "haeufig") und "ss" statt "ß" ("größer" -> "grösser", auch für
    Großschreibung wie "GRÖSSER"). Die Suche ignoriert ohnehin Groß- und
    Kleinschreibung; normalize() führt alle Formen auf denselben Schlüssel zurück.
    """
    spelling = " ".join(spelling.split()).lower()
    return {spelling, spelling.replace("ß", "ss"), spelling.translate(TRANSLITERATION)}


def build_matcher(weak_words: WeakWords) -> tuple[re.Pattern[str], dict[str, WeakWord]]:
    """Erzeugt einen regulären Ausdruck für alle Begriffe samt Nachschlagetabelle.

    Längere Begriffe haben Vorrang, damit z. B. "Einfach zu bedienen" vor
    "Einfach" gewinnt und jede Textstelle nur einmal gezählt wird. Die Begriffe
    müssen als ganze Wörter vorkommen; Leerraum darf beliebig (auch als
    Zeilenumbruch) auftreten. Groß-/Kleinschreibung spielt keine Rolle, und
    Umlaute werden auch in Ersatzschreibung gefunden ("haeufig", "groesser").

    Die Nachschlagetabelle ordnet ``normalize(Treffer)`` dem ``WeakWord`` zu.
    """
    lookup: dict[str, WeakWord] = {}
    spellings: set[str] = set()
    for words in weak_words.values():
        for word in words:
            for spelling in word.patterns:
                key = normalize(spelling)
                if key not in lookup:
                    lookup[key] = word
                    spellings.update(_document_spellings(spelling))

    if not lookup:
        return NO_MATCH, lookup

    regex = re.compile(rf"(?<!\w){_trie_pattern(spellings)}(?!\w)", re.IGNORECASE)
    return regex, lookup


def _line_rects(textpage: pdfium.PdfTextPage, start: int, end: int) -> list[Rect]:
    """Fasst die Zeichenboxen eines Treffers zu einem Rechteck je Zeile zusammen.

    Rechtecke haben das Format ``(links, unten, rechts, oben)`` in
    PDF-Koordinaten.
    """
    rects: list[Rect] = []
    for index in range(start, end):
        left, bottom, right, top = textpage.get_charbox(index, loose=True)
        if right <= left:
            # Von PDFium erzeugte Leerzeichen und Zeilenumbrüche haben keine Fläche.
            continue
        if rects and abs(rects[-1][1] - bottom) <= SAME_LINE_TOLERANCE and left >= rects[-1][0]:
            last = rects[-1]
            rects[-1] = (last[0], min(last[1], bottom), max(last[2], right), max(last[3], top))
        else:
            rects.append((left, bottom, right, top))
    return rects


def _rounded(values: Iterable[float], digits: int = 3) -> Array:
    return Array([round(value, digits) for value in values])


class _HighlightWriter:
    """Fügt einem PDF Highlight-Markierungen mit Kommentar hinzu.

    Jede Markierung erhält einen eigenen Darstellungsstrom, damit sie in allen
    Programmen gleich aussieht. Der Strom ist relativ zur Markierung gezeichnet;
    gleich große Markierungen (z. B. dasselbe Wort in derselben Schrift) teilen
    sich daher einen Strom, was die Datei klein hält.
    """

    def __init__(self, pdf: pikepdf.Pdf) -> None:
        self.pdf = pdf
        graphics_state = pdf.make_indirect(Dictionary(Type=Name.ExtGState, BM=Name.Multiply))
        self.resources = pdf.make_indirect(Dictionary(ExtGState=Dictionary(GS0=graphics_state)))
        self.appearances: dict[tuple[tuple[float, float], str], pikepdf.Object] = {}

    def _appearance(
        self, rects: Sequence[Rect], left: float, bottom: float, right: float, top: float
    ) -> pikepdf.Object:
        path = " ".join(
            f"{x0 - left:.1f} {y0 - bottom:.1f} {x1 - x0:.1f} {y1 - y0:.1f} re"
            for x0, y0, x1, y1 in rects
        )
        size = (round(right - left, 1), round(top - bottom, 1))
        key = (size, path)
        if key not in self.appearances:
            red, green, blue = HIGHLIGHT_COLOR
            content = f"/GS0 gs {red} {green} {blue} rg {path} f".encode()
            stream = Stream(
                self.pdf,
                content,
                Type=Name.XObject,
                Subtype=Name.Form,
                BBox=Array([0, 0, *size]),
                Resources=self.resources,
            )
            self.appearances[key] = self.pdf.make_indirect(stream)
        return self.appearances[key]

    def add(self, page_index: int, rects: Sequence[Rect], content: str) -> None:
        page = self.pdf.pages[page_index].obj
        left = min(rect[0] for rect in rects)
        bottom = min(rect[1] for rect in rects)
        right = max(rect[2] for rect in rects)
        top = max(rect[3] for rect in rects)
        quad_points = [
            value for x0, y0, x1, y1 in rects for value in (x0, y1, x1, y1, x0, y0, x1, y0)
        ]
        annotation = Dictionary(
            Type=Name.Annot,
            Subtype=Name.Highlight,
            Rect=_rounded((left, bottom, right, top)),
            QuadPoints=_rounded(quad_points),
            C=Array(HIGHLIGHT_COLOR),
            F=4,  # druckbar
            T=String(ANNOTATION_TITLE),
            Contents=String(content),
            P=page,
            AP=Dictionary(N=self._appearance(rects, left, bottom, right, top)),
        )
        if Name.Annots not in page:
            page.Annots = Array()
        page.Annots.append(self.pdf.make_indirect(annotation))

    def save(self, output_file: str | Path, *, keep_encryption: bool = False) -> None:
        # Objekt-Streams und Kompression halten die Datei bei vielen Treffern klein.
        self.pdf.save(
            output_file,
            object_stream_mode=pikepdf.ObjectStreamMode.generate,
            compress_streams=True,
            encryption=keep_encryption,  # True: Verschlüsselung des Originals übernehmen
        )


def _marking_allowed(pdf: pikepdf.Pdf, input_file: str | Path) -> bool:
    """Respektiert die Rechte des Dokuments: verbietet es Kommentare, wird nur gezählt."""
    if pdf.allow.modify_annotation:
        return True
    logger.warning(
        "%s: Die Rechte des Dokuments verbieten Kommentare; es wird nur gezählt, "
        "kein markiertes PDF erzeugt.",
        Path(input_file).name,
    )
    return False


def highlight_weak_words_in_pdf(
    input_file: str | Path,
    weak_words: WeakWords,
    output_file: str | Path | None = None,
    limits: InputLimits = DEFAULT_LIMITS,
) -> Findings:
    """Zählt die Weak-Words in einem PDF und markiert sie optional.

    Ist ``output_file`` angegeben, werden die Fundstellen hervorgehoben, mit dem
    Kommentar des Begriffs versehen und das Ergebnis dort gespeichert, sofern
    die Rechte des Dokuments Kommentare erlauben. Eine Verschlüsselung des
    Originals (samt Rechten) bleibt im markierten PDF erhalten.

    Gibt die ``Findings`` zurück. Ein PDF, das nicht verarbeitet werden kann
    (zu groß, beschädigt, Passwort), löst ``PdfInputError`` aus, bevor etwas
    geschrieben wird.
    """
    logger.debug("Verarbeite PDF: %s", input_file)
    _check_size(input_file, limits)
    regex, lookup = build_matcher(weak_words)
    document = _open_document(input_file)
    findings = Findings(page_count=len(document))
    try:
        _check_pages(findings.page_count, limits)
        with pikepdf.open(input_file) if output_file is not None else nullcontext() as pdf:
            allowed = pdf is not None and _marking_allowed(pdf, input_file)
            writer = _HighlightWriter(pdf) if pdf is not None and allowed else None
            for page_index in range(findings.page_count):
                page = document[page_index]
                textpage = page.get_textpage()
                # Der Seitentext entspricht Zeichen für Zeichen den Indizes der
                # Textanalyse; Treffer lassen sich daher direkt verorten.
                text = textpage.get_text_range()
                if not text.strip():
                    findings.pages_without_text.append(page_index + 1)
                for match in regex.finditer(text):
                    word = lookup[normalize(match.group(0))]
                    findings.weak_word_counts[word] += 1
                    findings.category_counts[word.category] += 1
                    if writer is not None:
                        rects = _line_rects(textpage, *match.span())
                        writer.add(page_index, rects, f"{word.term}: {word.comment}")
                textpage.close()
                page.close()
            if writer is not None and output_file is not None:
                writer.save(output_file, keep_encryption=writer.pdf.is_encrypted)
                findings.marked = True
                logger.debug("Markiertes PDF geschrieben: %s", output_file)
    finally:
        document.close()

    if findings.pages_without_text:
        logger.warning(
            "%s: %d von %d Seite(n) ohne Text (z. B. gescannt); dort wurde nichts geprüft.",
            Path(input_file).name,
            len(findings.pages_without_text),
            findings.page_count,
        )
    return findings
