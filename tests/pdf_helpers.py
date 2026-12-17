"""Hilfsfunktionen, um erzeugte PDFs in Tests auszulesen."""

from dataclasses import dataclass

import pikepdf
import pypdfium2 as pdfium


def read_text(path):
    """Text jeder Seite, Leerraum zu einzelnen Leerzeichen zusammengefasst."""
    document = pdfium.PdfDocument(path)
    try:
        pages = []
        for index in range(len(document)):
            page = document[index]
            textpage = page.get_textpage()
            pages.append(" ".join(textpage.get_text_range().split()))
            textpage.close()
            page.close()
        return pages
    finally:
        document.close()


@dataclass
class Annotation:
    page: int
    subtype: str
    title: str
    content: str
    rects: list  # (links, unten, rechts, oben) je Zeile aus den QuadPoints
    appearance: tuple  # Objektnummer und Generation des Darstellungsstroms
    marked_text: list  # Text unter jedem Rechteck


def read_annotations(path):
    """Alle Markierungen samt dem Text, der darunter liegt."""
    result = []
    document = pdfium.PdfDocument(path)
    try:
        with pikepdf.open(path) as pdf:
            for index, pdf_page in enumerate(pdf.pages):
                page = document[index]
                textpage = page.get_textpage()
                for annotation in pdf_page.obj.get("/Annots", []):
                    quads = [float(value) for value in annotation.get("/QuadPoints", [])]
                    rects = [
                        (quads[i], quads[i + 5], quads[i + 2], quads[i + 1])
                        for i in range(0, len(quads), 8)
                    ]
                    appearance = annotation.get("/AP", {}).get("/N")
                    result.append(
                        Annotation(
                            page=index,
                            subtype=str(annotation.Subtype),
                            title=str(annotation.get("/T", "")),
                            content=str(annotation.get("/Contents", "")),
                            rects=rects,
                            appearance=appearance.objgen if appearance is not None else None,
                            marked_text=[
                                textpage.get_text_bounded(*rect).strip() for rect in rects
                            ],
                        )
                    )
                textpage.close()
                page.close()
    finally:
        document.close()
    return result
