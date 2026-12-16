"""Zentrale Konfiguration: Standardpfade, Standardsprachen und Logging."""

import logging
from pathlib import Path

# Die mitgelieferte Weak-Words-Liste liegt neben dem Quellcode und wird
# unabhängig vom aktuellen Arbeitsverzeichnis gefunden.
WEAK_WORDS_FILE = Path(__file__).resolve().parent / "weak_words.yaml"

DEFAULT_INPUT_DIR = Path("data/input")
DEFAULT_OUTPUT_DIR = Path("data/output")
DEFAULT_LANGUAGES = ("english", "deutsch")

LOG_FORMAT = "%(asctime)s - %(levelname)s - %(message)s"

logger = logging.getLogger("weakwords")


def setup_logging(level=logging.INFO, log_file=None):
    """Konfiguriert das Logging auf der Konsole und optional in einer Datei."""
    handlers = [logging.StreamHandler()]
    if log_file is not None:
        handlers.append(logging.FileHandler(log_file, encoding="utf-8"))
    logging.basicConfig(level=level, format=LOG_FORMAT, handlers=handlers, force=True)
