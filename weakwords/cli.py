"""Kommandozeile des Weak-Words Analysis Tools.

Alle PDF-Dateien des Eingabeordners werden analysiert. Je Datei entstehen im
Ausgabeordner ein PDF mit markierten Weak-Words und eine Zusammenfassung.
"""

import argparse
import logging
from pathlib import Path

from weakwords import __version__
from weakwords.config import (
    DEFAULT_INPUT_DIR,
    DEFAULT_LANGUAGES,
    DEFAULT_OUTPUT_DIR,
    WEAK_WORDS_FILE,
    logger,
    setup_logging,
)
from weakwords.pdf_processor import highlight_weak_words_in_pdf
from weakwords.summary_generator import save_summary_as_pdf
from weakwords.weak_words_loader import load_weak_words


def process_all_files(input_folder, output_folder, weak_words, languages, apply_marking=True):
    """Analysiert alle PDF-Dateien im Eingabeordner.

    Gibt die Anzahl der erfolgreich verarbeiteten und der fehlgeschlagenen
    Dateien zurück. Ein Fehler in einer Datei bricht die übrigen nicht ab.
    """
    input_folder = Path(input_folder)
    output_folder = Path(output_folder)
    output_folder.mkdir(parents=True, exist_ok=True)
    suffix = "_".join(languages)
    processed = failed = 0

    pdf_files = sorted(
        path for path in input_folder.iterdir() if path.is_file() and path.suffix.lower() == ".pdf"
    )
    logger.info("Starte die Verarbeitung von %d PDF-Datei(en).", len(pdf_files))

    for pdf_file in pdf_files:
        logger.info("Verarbeite Datei: %s", pdf_file.name)
        marked_pdf = output_folder / f"{pdf_file.stem}_weak_words_marked.pdf"
        summary_pdf = output_folder / f"{pdf_file.stem}_weak_words_findings_{suffix}.pdf"
        try:
            category_counts, weak_word_counts = highlight_weak_words_in_pdf(
                pdf_file, weak_words, marked_pdf if apply_marking else None
            )
            save_summary_as_pdf(
                pdf_file, weak_words, category_counts, weak_word_counts, summary_pdf
            )
        except Exception:
            logger.exception("Fehler beim Verarbeiten der Datei %s", pdf_file.name)
            failed += 1
        else:
            processed += 1

    return processed, failed


def build_parser():
    parser = argparse.ArgumentParser(
        prog="weakwords",
        description="Analysiert und markiert Weak-Words in PDF-Dokumenten.",
    )
    parser.add_argument(
        "-i", "--input-dir", type=Path, default=DEFAULT_INPUT_DIR, help="Ordner mit den PDFs"
    )
    parser.add_argument(
        "-o", "--output-dir", type=Path, default=DEFAULT_OUTPUT_DIR, help="Ordner für Ergebnisse"
    )
    parser.add_argument(
        "-l",
        "--languages",
        nargs="+",
        default=list(DEFAULT_LANGUAGES),
        help="Sprachen der Weak-Words-Liste (Standard: %(default)s)",
    )
    parser.add_argument(
        "-w",
        "--weak-words-file",
        type=Path,
        default=WEAK_WORDS_FILE,
        help="YAML-Datei mit den Weak-Words",
    )
    parser.add_argument(
        "--no-marking", action="store_true", help="nur zählen, kein markiertes PDF erzeugen"
    )
    parser.add_argument(
        "--log-file", type=Path, help="Protokoll zusätzlich in diese Datei schreiben"
    )
    parser.add_argument("-v", "--verbose", action="store_true", help="ausführliche Ausgabe")
    parser.add_argument("--version", action="version", version=f"%(prog)s {__version__}")
    return parser


def main(argv=None):
    """Einstiegspunkt; gibt den Exit-Code zurück (0 = alle Dateien verarbeitet)."""
    args = build_parser().parse_args(argv)
    setup_logging(logging.DEBUG if args.verbose else logging.INFO, args.log_file)

    if not args.input_dir.is_dir():
        logger.error("Der Eingabeordner '%s' existiert nicht.", args.input_dir)
        return 1

    try:
        weak_words = load_weak_words(args.weak_words_file, args.languages)
    except (OSError, ValueError) as error:
        logger.error("Die Weak-Words konnten nicht geladen werden: %s", error)
        return 1

    processed, failed = process_all_files(
        args.input_dir, args.output_dir, weak_words, args.languages, not args.no_marking
    )
    logger.info("Fertig: %d Datei(en) verarbeitet, %d fehlgeschlagen.", processed, failed)
    return 1 if failed else 0
