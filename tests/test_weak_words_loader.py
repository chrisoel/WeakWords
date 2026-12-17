import logging

import pytest

from weakwords.weak_words_loader import WeakWord, load_weak_words, normalize


def write_yaml(tmp_path, content):
    path = tmp_path / "weak_words.yaml"
    path.write_text(content, encoding="utf-8")
    return path


def test_normalize_collapses_whitespace_and_case():
    assert normalize("  In  der\nZUKUNFT ") == "in der zukunft"


def test_normalize_treats_umlauts_like_their_transliteration():
    assert normalize("Häufig") == normalize("haeufig") == normalize("HAEUFIG") == "haeufig"
    assert normalize("Größer") == normalize("groesser") == normalize("GRÖSSER") == "groesser"
    assert normalize("Übersichtlich") == normalize("Uebersichtlich")


def test_patterns_contain_term_and_variants():
    word = WeakWord("Oft", "Wie oft?", "Menge", ("Oftmals",))
    assert word.patterns == ("Oft", "Oftmals")


def test_loads_plain_and_extended_entries(tmp_path):
    path = write_yaml(
        tmp_path,
        """
deutsch:
  Menge:
    Oft: "Wie oft genau?"
    Könnte:
      comment: "Passiert es?"
      variants: [Könnten]
    Kann: {comment: "Was passiert tatsächlich?"}
""",
    )
    assert load_weak_words(path, ["deutsch"]) == {
        "Menge": [
            WeakWord("Oft", "Wie oft genau?", "Menge"),
            WeakWord("Könnte", "Passiert es?", "Menge", ("Könnten",)),
            WeakWord("Kann", "Was passiert tatsächlich?", "Menge"),
        ]
    }


def test_combines_languages_and_merges_equal_categories(tmp_path):
    path = write_yaml(
        tmp_path,
        """
deutsch:
  Allgemein:
    Oft: "Wie oft?"
english:
  Allgemein:
    Often: "How often?"
  Timing:
    Soon: "How soon?"
""",
    )
    result = load_weak_words(path, ["deutsch", "english"])
    assert [word.term for word in result["Allgemein"]] == ["Oft", "Often"]
    assert [word.term for word in result["Timing"]] == ["Soon"]


def test_each_spelling_belongs_to_first_entry(tmp_path, caplog):
    path = write_yaml(
        tmp_path,
        """
english:
  Buzzwords:
    Robust: "How is it measured?"
    Etc.: "What else?"
deutsch:
  Schlagwörter:
    ROBUST: "Wie wird das gemessen?"
    Usw.:
      comment: "Was noch?"
      variants: ["etc.", "usf."]
    Etc.:
      comment: "Was noch?"
      variants: ["Und so weiter"]
""",
    )
    with caplog.at_level(logging.DEBUG, logger="weakwords"):
        result = load_weak_words(path, ["english", "deutsch"])

    assert result["Schlagwörter"] == [
        WeakWord("Usw.", "Was noch?", "Schlagwörter", ("usf.",)),
        WeakWord("Etc.", "Was noch?", "Schlagwörter", ("Und so weiter",)),
    ]
    assert "'ROBUST' ist bereits vorhanden" in caplog.text


def test_missing_language_raises(tmp_path):
    path = write_yaml(tmp_path, "deutsch:\n  Menge:\n    Oft: 'Wie oft?'\n")
    with pytest.raises(ValueError, match="Sprache\\(n\\) english, klingonisch nicht"):
        load_weak_words(path, ["deutsch", "english", "klingonisch"])


def test_missing_file_raises(tmp_path):
    with pytest.raises(FileNotFoundError):
        load_weak_words(tmp_path / "fehlt.yaml", ["deutsch"])


@pytest.mark.parametrize(
    ("content", "message"),
    [
        ("deutsch: [unclosed", "kein gültiges YAML"),
        ("- nur\n- eine\n- Liste\n", "keine Zuordnung von Sprachen"),
        ("deutsch: text\n", "'deutsch' enthält keine Kategorien"),
        ("deutsch:\n  Menge: [Oft]\n", "'Menge' enthält keine Begriffe"),
        ("deutsch:\n  Menge:\n    Oft: 5\n", "Ungültiger Eintrag für 'Oft'"),
        ("deutsch:\n  Menge:\n    Oft: {variants: [Oftmals]}\n", "Ungültiger Eintrag"),
        ("deutsch:\n  Menge:\n    Oft: {comment: 'x', variants: Oftmals}\n", "Ungültiger Eintrag"),
        ("deutsch:\n  Menge:\n    Oft: {comment: 'x', kommentar: 'y'}\n", "Ungültiger Eintrag"),
    ],
)
def test_invalid_content_raises(tmp_path, content, message):
    path = write_yaml(tmp_path, content)
    with pytest.raises(ValueError, match=message):
        load_weak_words(path, ["deutsch"])
