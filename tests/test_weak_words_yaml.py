"""Prüft die mitgelieferte Weak-Words-Liste auf Konsistenz."""

import pytest
import yaml

from weakwords.config import DEFAULT_LANGUAGES, WEAK_WORDS_FILE
from weakwords.pdf_processor import build_matcher
from weakwords.weak_words_loader import TRANSLITERATION, load_weak_words, normalize


class UniqueKeyLoader(yaml.SafeLoader):
    """YAML-Loader, der doppelte Schlüssel ablehnt statt sie zu überschreiben."""

    def construct_mapping(self, node, deep=False):
        keys = [self.construct_object(key, deep=deep) for key, _ in node.value]
        duplicates = {key for key in keys if keys.count(key) > 1}
        if duplicates:
            raise ValueError(f"Doppelte Schlüssel: {sorted(duplicates)}")
        return super().construct_mapping(node, deep)


@pytest.fixture(scope="module")
def raw_data():
    with WEAK_WORDS_FILE.open(encoding="utf-8") as file:
        return yaml.load(file, Loader=UniqueKeyLoader)


def test_unique_key_loader_detects_duplicates():
    with pytest.raises(ValueError, match="Doppelte Schlüssel"):
        yaml.load("a: 1\na: 2\n", Loader=UniqueKeyLoader)


def test_contains_default_languages(raw_data):
    assert set(raw_data) == set(DEFAULT_LANGUAGES)


@pytest.mark.parametrize("language", DEFAULT_LANGUAGES)
def test_language_is_consistent(raw_data, language):
    words = load_weak_words(WEAK_WORDS_FILE, [language])

    # Jede Kategorie und jeder Begriff der Datei wird geladen: keine Schreibweise
    # kommt innerhalb einer Sprache doppelt vor.
    assert list(words) == list(raw_data[language])
    for category, entries in words.items():
        raw_entries = raw_data[language][category]
        assert [word.term for word in entries] == [str(term) for term in raw_entries]
        for word in entries:
            raw_entry = raw_entries[word.term]
            raw_variants = raw_entry.get("variants", []) if isinstance(raw_entry, dict) else []
            assert list(word.variants) == raw_variants, f"Doppelte Variante bei '{word.term}'"

    for entries in words.values():
        for word in entries:
            assert word.comment.strip(), f"Kommentar fehlt bei '{word.term}'"
            # Die PDF-Zusammenfassung kann nur Latin-1 darstellen.
            word.comment.encode("latin-1")
            word.term.encode("latin-1")
            for pattern in word.patterns:
                assert pattern == pattern.strip()
                assert normalize(pattern), f"Leere Schreibweise bei '{word.term}'"


def test_all_spellings_are_found_as_whole_text(raw_data):
    words = load_weak_words(WEAK_WORDS_FILE, list(raw_data))
    regex, lookup = build_matcher(words)

    assert len(lookup) > 1500
    for entries in words.values():
        for word in entries:
            for spelling in word.patterns:
                # So, wie die Schreibweise in einem Dokument stehen kann: auch in
                # Großbuchstaben, mit Zeilenumbruch und in Ersatzschreibung.
                transliterated = spelling.lower().translate(TRANSLITERATION)
                variants = {
                    spelling,
                    spelling.upper(),
                    "\n".join(spelling.split()),
                    transliterated,
                    transliterated.upper(),
                }
                for text in variants:
                    match = regex.fullmatch(text)
                    assert match, f"'{text}' wird nicht gefunden"
                    # Die Schreibweise gehört dem zuerst geladenen Eintrag, der sie nennt.
                    assert lookup[normalize(match.group(0))] is lookup[normalize(spelling)]
