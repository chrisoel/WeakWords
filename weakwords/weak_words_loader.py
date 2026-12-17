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
"""

from dataclasses import dataclass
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
    def patterns(self):
        """Alle Schreibweisen, nach denen im Dokument gesucht wird."""
        return (self.term, *self.variants)


# Ersatzschreibungen für Umlaute und "ß", wie sie ohne deutsche Tastatur üblich sind.
TRANSLITERATION = str.maketrans({"ä": "ae", "ö": "oe", "ü": "ue", "ß": "ss"})


def normalize(text):
    """Vereinheitlicht Text für Vergleiche.

    Leerraum wird zu einzelnen Leerzeichen, Groß-/Kleinschreibung spielt keine
    Rolle, und Umlaute gelten als gleich mit ihrer Ersatzschreibung: "Häufig",
    "haeufig" und "HAEUFIG" ergeben dasselbe, ebenso "größer" und "groesser".
    """
    return " ".join(str(text).split()).casefold().translate(TRANSLITERATION)


def _parse_entry(term, entry, category):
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


def load_weak_words(file_path, languages):
    """Lädt die Weak-Words der angegebenen Sprachen.

    Gibt ``{Kategorie: [WeakWord, ...]}`` in der Reihenfolge der YAML-Datei
    zurück. Jede Schreibweise gehört zum ersten Eintrag, der sie nennt (z. B.
    wenn derselbe Begriff in zwei Sprachen vorkommt), damit kein Treffer
    doppelt gezählt wird.
    """
    logger.debug("Lade Weak-Words aus '%s' für die Sprachen: %s", file_path, ", ".join(languages))

    with Path(file_path).open(encoding="utf-8") as file:
        try:
            data = yaml.safe_load(file)
        except yaml.YAMLError as error:
            raise ValueError(f"Die Datei '{file_path}' ist kein gültiges YAML: {error}") from error

    if not isinstance(data, dict):
        raise ValueError(f"Die Datei '{file_path}' enthält keine Zuordnung von Sprachen.")

    missing = [language for language in languages if language not in data]
    if missing:
        raise ValueError(f"Sprache(n) {', '.join(missing)} nicht in der YAML-Datei gefunden.")

    weak_words = {}
    seen = set()
    for language in languages:
        categories = data[language]
        if not isinstance(categories, dict):
            raise ValueError(f"Die Sprache '{language}' enthält keine Kategorien.")
        for category, entries in categories.items():
            if not isinstance(entries, dict):
                raise ValueError(f"Die Kategorie '{category}' enthält keine Begriffe.")
            for term, entry in entries.items():
                word = _parse_entry(term, entry, str(category))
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
