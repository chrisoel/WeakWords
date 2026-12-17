"""Verarbeitet PDF-Dateien: zählen, markieren und zusammenfassen.

Kommandozeile und Oberfläche nutzen dieselben Funktionen.
"""

from collections.abc import Callable, Iterable
from dataclasses import dataclass
from pathlib import Path

from weakwords.config import logger
from weakwords.pdf_processor import (
    DEFAULT_LIMITS,
    InputLimits,
    InputTooLargeError,
    highlight_weak_words_in_pdf,
)
from weakwords.summary_generator import default_report_language, save_summary_as_pdf
from weakwords.weak_words_loader import WeakWords

# Wird nach jeder Datei aufgerufen: (erledigt, gesamt, Datei, erfolgreich)
ProgressCallback = Callable[[int, int, Path, bool], None]


@dataclass(frozen=True)
class OutputOptions:
    """Wohin und in welcher Form die Ergebnisse geschrieben werden."""

    output_folder: Path
    languages: tuple[str, ...]
    apply_marking: bool = True
    report_language: str | None = None  # None: passend zu ``languages``
    limits: InputLimits = DEFAULT_LIMITS

    @property
    def summary_language(self) -> str:
        return self.report_language or default_report_language(self.languages)

    def marked_pdf(self, pdf_file: Path) -> Path:
        return self.output_folder / f"{pdf_file.stem}_weak_words_marked.pdf"

    def summary_pdf(self, pdf_file: Path) -> Path:
        suffix = "_".join(self.languages)
        return self.output_folder / f"{pdf_file.stem}_weak_words_findings_{suffix}.pdf"


def find_pdf_files(folder: Path) -> list[Path]:
    """Alle PDF-Dateien eines Ordners (ohne Unterordner), nach Namen sortiert."""
    return sorted(
        path for path in Path(folder).iterdir() if path.is_file() and path.suffix.lower() == ".pdf"
    )


def process_files(
    pdf_files: Iterable[Path],
    weak_words: WeakWords,
    options: OutputOptions,
    on_progress: ProgressCallback | None = None,
) -> tuple[int, int]:
    """Analysiert die angegebenen PDF-Dateien.

    Gibt die Anzahl der erfolgreich verarbeiteten und der fehlgeschlagenen
    Dateien zurück. Ein Fehler in einer Datei bricht die übrigen nicht ab.
    """
    pdf_files = [Path(path) for path in pdf_files]
    options.output_folder.mkdir(parents=True, exist_ok=True)
    processed = failed = 0
    logger.info("Starte die Verarbeitung von %d PDF-Datei(en).", len(pdf_files))

    for pdf_file in pdf_files:
        logger.info("Verarbeite Datei: %s", pdf_file.name)
        try:
            findings = highlight_weak_words_in_pdf(
                pdf_file,
                weak_words,
                options.marked_pdf(pdf_file) if options.apply_marking else None,
                options.limits,
            )
            save_summary_as_pdf(
                pdf_file,
                weak_words,
                findings,
                options.summary_pdf(pdf_file),
                language=options.summary_language,
            )
            succeeded = True
        except InputTooLargeError as error:
            logger.error("Datei %s übersprungen: %s", pdf_file.name, error)
            succeeded = False
        except Exception:
            logger.exception("Fehler beim Verarbeiten der Datei %s", pdf_file.name)
            succeeded = False
        processed += succeeded
        failed += not succeeded
        if on_progress is not None:
            on_progress(processed + failed, len(pdf_files), pdf_file, succeeded)

    return processed, failed
