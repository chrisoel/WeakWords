"""Lädt und validiert die Weak-Words aus einer YAML-Datei.

Aufbau der YAML-Datei::

    <sprache>:
      <Kategorie>:
        <Begriff>: "Kommentar"
        <Begriff>:
          comment: "Kommentar"
          variants: [<Flexionsform>, ...]

Varianten (z. B. flektierte Formen) werden wie der Begriff selbst gesucht und
unter dem Begriff gezählt.

Jede Schreibweise darf je Sprache nur einmal vorkommen. Zwischen Sprachen sind
gleiche Schreibweisen erlaubt (Lehnwörter wie "Robust" oder "TBD"); gezählt
werden sie beim Begriff der zuerst gewählten Sprache.
"""

from collections import Counter
from collections.abc import Iterable
from dataclasses import dataclass, field
from pathlib import Path

import yaml

from weakwords.config import logger


@dataclass(frozen=True)
class WeakWord:
    """Ein schwacher Begriff mit Kommentar, Kategorie und optionalen Varianten."""

    term: str
    comment: str
    category: str
    variants: tuple[str, ...] = ()

    @property
    def patterns(self) -> tuple[str, ...]:
        """Alle Schreibweisen, nach denen im Dokument gesucht wird."""
        return (self.term, *self.variants)


WeakWords = dict[str, list[WeakWord]]


@dataclass
class Findings:
    """Ergebnis der Analyse eines Dokuments."""

    category_counts: Counter[str] = field(default_factory=Counter)
    weak_word_counts: Counter[WeakWord] = field(default_factory=Counter)
    page_count: int = 0
    # Seitennummern (ab 1) ohne Text, z. B. gescannt: dort wurde nichts geprüft.
    pages_without_text: list[int] = field(default_factory=list)
    marked: bool = False  # True, wenn ein markiertes PDF geschrieben wurde

    @property
    def total(self) -> int:
        return sum(self.category_counts.values())


# Ersatzschreibungen für Umlaute und "ß", wie sie ohne deutsche Tastatur üblich sind.
TRANSLITERATION = str.maketrans({"ä": "ae", "ö": "oe", "ü": "ue", "ß": "ss"})


def normalize(text: object) -> str:
    """Vereinheitlicht Text für Vergleiche.

    Leerraum wird zu einzelnen Leerzeichen, Groß-/Kleinschreibung spielt keine
    Rolle, und Umlaute gelten als gleich mit ihrer Ersatzschreibung: "Häufig",
    "haeufig" und "HAEUFIG" ergeben dasselbe, ebenso "größer" und "groesser".
    """
    return " ".join(str(text).split()).casefold().translate(TRANSLITERATION)


def _parse_entry(term: object, entry: object, category: str) -> WeakWord:
    """Wandelt einen YAML-Eintrag in ein ``WeakWord`` um."""
    if isinstance(entry, str):
        return WeakWord(str(term), entry, category)
    if isinstance(entry, dict) and isinstance(entry.get("comment"), str):
        variants = entry.get("variants", [])
        if isinstance(variants, list) and not set(entry) - {"comment", "variants"}:
            return WeakWord(str(term), entry["comment"], category, tuple(str(v) for v in variants))
    raise ValueError(
        f"Ungültiger Eintrag für '{term}' in Kategorie '{category}': erwartet wird ein "
        "Kommentar oder eine Zuordnung mit 'comment' und optional 'variants'."
    )


def _read_yaml(file_path: str | Path) -> dict[object, object]:
    with Path(file_path).open(encoding="utf-8") as file:
        try:
            data = yaml.safe_load(file)
        except yaml.YAMLError as error:
            raise ValueError(f"Die Datei '{file_path}' ist kein gültiges YAML: {error}") from error
    if not isinstance(data, dict):
        raise ValueError(f"Die Datei '{file_path}' enthält keine Zuordnung von Sprachen.")
    return data


def read_languages(file_path: str | Path) -> list[str]:
    """Die Sprachen, die eine Weak-Words-Datei enthält, in ihrer Reihenfolge."""
    return [str(language) for language in _read_yaml(file_path)]


def load_weak_words(file_path: str | Path, languages: Iterable[str]) -> WeakWords:
    """Lädt die Weak-Words der angegebenen Sprachen.

    Gibt ``{Kategorie: [WeakWord, ...]}`` in der Reihenfolge der YAML-Datei
    zurück. Kommt eine Schreibweise in mehreren Sprachen vor, gehört sie zum
    Eintrag der zuerst gewählten Sprache, damit kein Treffer doppelt gezählt
    wird. Doppelte Schreibweisen innerhalb einer Sprache sind ein Fehler.
    """
    languages = list(languages)
    logger.debug("Lade Weak-Words aus '%s' für die Sprachen: %s", file_path, ", ".join(languages))
    data = _read_yaml(file_path)
    missing = [language for language in languages if language not in data]
    if missing:
        raise ValueError(f"Sprache(n) {', '.join(missing)} nicht in der YAML-Datei gefunden.")

    weak_words: WeakWords = {}
    seen: set[str] = set()  # Schreibweisen, die schon einem Begriff gehören
    for language in languages:
        own: dict[str, str] = {}  # normalisierte Schreibweise -> Begriff dieser Sprache
        categories = data[language]
        if not isinstance(categories, dict):
            raise ValueError(f"Die Sprache '{language}' enthält keine Kategorien.")
        for category, entries in categories.items():
            if not isinstance(entries, dict):
                raise ValueError(f"Die Kategorie '{category}' enthält keine Begriffe.")
            for term, entry in entries.items():
                word = _parse_entry(term, entry, str(category))
                for pattern in word.patterns:
                    key = normalize(pattern)
                    if key in own:
                        raise ValueError(
                            f"Die Schreibweise '{pattern}' kommt in der Sprache '{language}' "
                            f"doppelt vor (bei '{own[key]}' und '{word.term}')."
                        )
                    own[key] = word.term
                patterns = [p for p in word.patterns if normalize(p) not in seen]
                if not patterns:
                    logger.debug("Begriff '%s' ist bereits vorhanden und wird übersprungen.", term)
                    continue
                seen.update(normalize(pattern) for pattern in patterns)
                variants = tuple(p for p in patterns if p in word.variants)
                word = WeakWord(word.term, word.comment, word.category, variants)
                weak_words.setdefault(word.category, []).append(word)

    total = sum(len(words) for words in weak_words.values())
    logger.info("%d Weak-Words in %d Kategorien geladen.", total, len(weak_words))
    return weak_words
