"""Kommandozeile des Weak-Words Analysis Tools.

Alle PDF-Dateien des Eingabeordners werden analysiert. Je Datei entstehen im
Ausgabeordner ein PDF mit markierten Weak-Words und eine Zusammenfassung.
"""

import argparse
import logging
from collections.abc import Sequence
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
from weakwords.pdf_processor import DEFAULT_LIMITS, InputLimits
from weakwords.processing import OutputOptions, find_pdf_files, process_files
from weakwords.summary_generator import REPORT_LANGUAGES
from weakwords.weak_words_loader import load_weak_words


def _non_negative(text: str) -> int:
    try:
        value = int(text)
    except ValueError:
        value = -1
    if value < 0:
        raise argparse.ArgumentTypeError(f"ganze Zahl ab 0 erwartet, nicht '{text}'")
    return value


def build_parser() -> argparse.ArgumentParser:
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
        "-r",
        "--report-language",
        choices=REPORT_LANGUAGES,
        help="Sprache der Zusammenfassung (Standard: deutsch, wenn deutsche Weak-Words "
        "geprüft werden, sonst english)",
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
        "--max-pages",
        type=_non_negative,
        default=DEFAULT_LIMITS.max_pages,
        help="größere PDFs überspringen; 0 = unbegrenzt (Standard: %(default)s)",
    )
    parser.add_argument(
        "--max-megabytes",
        type=_non_negative,
        default=DEFAULT_LIMITS.max_megabytes,
        help="größere PDFs überspringen; 0 = unbegrenzt (Standard: %(default)s)",
    )
    parser.add_argument(
        "--log-file", type=Path, help="Protokoll zusätzlich in diese Datei schreiben"
    )
    parser.add_argument("-v", "--verbose", action="store_true", help="ausführliche Ausgabe")
    parser.add_argument("--version", action="version", version=f"%(prog)s {__version__}")
    return parser


def main(argv: Sequence[str] | None = None) -> int:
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

    options = OutputOptions(
        output_folder=args.output_dir,
        languages=tuple(args.languages),
        apply_marking=not args.no_marking,
        report_language=args.report_language,
        limits=InputLimits(args.max_pages, args.max_megabytes),
    )
    processed, failed = process_files(find_pdf_files(args.input_dir), weak_words, options)
    logger.info("Fertig: %d Datei(en) verarbeitet, %d fehlgeschlagen.", processed, failed)
    return 1 if failed else 0
