"""Erzeugt das englische Beispieldokument data/input/testdatei_englisch.pdf.

Es zeigt typische Weak-Words in englischen Anforderungen und deutsche Begriffe
in Ersatzschreibung (ae/oe/ue/ss). Aufruf: python scripts/create_example_pdf.py
"""

from pathlib import Path

from reportlab.lib.pagesizes import A4
from reportlab.lib.utils import simpleSplit
from reportlab.pdfgen.canvas import Canvas

OUTPUT = Path(__file__).resolve().parent.parent / "data" / "input" / "testdatei_englisch.pdf"
MARGIN = 60

PARAGRAPHS = [
    ("Helvetica-Bold", 14, "Requirements Specification - Order Portal (Draft)"),
    ("Helvetica-Bold", 11, "1 Performance"),
    (
        "Helvetica",
        10,
        "REQ-01: The portal should load quickly, even when many users are logged in at the "
        "same time. Response times shall be as short as possible and the search should "
        "usually return relevant results within a reasonable time.",
    ),
    (
        "Helvetica",
        10,
        "REQ-02: The system must be scalable and robust. It should handle large amounts of "
        "data efficiently, etc.",
    ),
    ("Helvetica-Bold", 11, "2 Usability"),
    (
        "Helvetica",
        10,
        "REQ-03: The user interface shall be intuitive and user-friendly. Error messages "
        "should be clear and appropriate for the user. Some fields may be optional.",
    ),
    (
        "Helvetica",
        10,
        "REQ-04: Where possible, the order history should be easy to filter. The export "
        "format is TBD.",
    ),
    ("Helvetica-Bold", 11, "3 Interfaces"),
    (
        "Helvetica",
        10,
        "REQ-05: The portal could later be connected to other systems as needed. The "
        "interface will be state-of-the-art and flexible enough for future extensions.",
    ),
    ("Helvetica-Bold", 11, "4 Hinweise des Fachbereichs (ohne Umlaute erfasst)"),
    (
        "Helvetica",
        10,
        "Die Bestellungen sollen moeglichst schnell bearbeitet werden. Haeufig genutzte "
        "Funktionen muessen uebersichtlich angeordnet sein. Groessere Datenmengen werden "
        "gegebenenfalls spaeter migriert.",
    ),
]


def main() -> None:
    width, height = A4
    canvas = Canvas(str(OUTPUT), pagesize=A4, invariant=True)
    canvas.setTitle("Requirements Specification - Order Portal")
    y = height - MARGIN
    for font, size, text in PARAGRAPHS:
        y -= size * 0.6
        for line in simpleSplit(text, font, size, width - 2 * MARGIN):
            y -= size * 1.4
            canvas.setFont(font, size)
            canvas.drawString(MARGIN, y, line)
    canvas.save()
    print(f"Geschrieben: {OUTPUT}")


if __name__ == "__main__":
    main()
