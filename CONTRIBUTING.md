# Mitwirken

Danke fürs Mitmachen! Diese Seite beschreibt die wiederkehrenden Aufgaben.
Fragen und Vorschläge gerne als [Issue](https://github.com/chrisoel/WeakWords/issues/new/choose).

## Einrichten

```bash
python -m venv .venv
source .venv/bin/activate        # Windows: .venv\Scripts\activate
pip install -r requirements-dev.txt
pre-commit install               # ruff und mypy laufen dann vor jedem Commit
```

Für die Tests der Oberfläche wird tkinter gebraucht (bei Python von python.org
enthalten, unter Debian/Ubuntu Paket `python3-tk`). Ohne Bildschirm laufen sie
mit `xvfb-run -a pytest`.

## Vor jedem Commit

```bash
pre-commit run --all-files   # Formatierung, ruff, mypy, YAML/TOML
pytest                       # 100 % Zeilen- und Zweigabdeckung sind Pflicht
```

Neue Funktionen brauchen Tests; Code, der nicht getestet werden kann, gibt es
in diesem Projekt bisher nicht (kein `pragma: no cover` außer für fehlende
Anzeige in den Tests). Neue Funktionen und Korrekturen gehören in den
Abschnitt „Unveröffentlicht“ bzw. die nächste Version in `CHANGELOG.md`.

## Projektaufbau

| Modul | Aufgabe |
| --- | --- |
| `weakwords/weak_words_loader.py` | YAML laden und prüfen, `normalize()` |
| `weakwords/pdf_processor.py` | Suchmuster (Präfixbaum), Treffer zählen und markieren |
| `weakwords/summary_generator.py` | Zusammenfassung als PDF (Deutsch/Englisch) |
| `weakwords/processing.py` | mehrere Dateien verarbeiten (gemeinsam für CLI und GUI) |
| `weakwords/cli.py`, `weakwords/gui.py` | Kommandozeile und Oberfläche |
| `tests/test_mengengeruest.py` | Höchstmengen (`pytest -m mengengeruest --no-cov`) |

## Weak-Words ergänzen

1. Begriff in `weakwords/weak_words.yaml` in der passenden Sprache und Kategorie
   eintragen, mit einem Kommentar, der die Rückfrage an den Autor formuliert
   („Wie oft genau?“). Flektierte Formen und Abkürzungen gehören in `variants`.
2. Umlaute nur einmal eintragen – „haeufig“ wird für „häufig“ automatisch
   gefunden.
3. Eine Schreibweise darf je Sprache nur einmal vorkommen; das Laden bricht
   sonst mit einer Meldung ab, die beide Einträge nennt.
4. Kommentare nur mit Zeichen aus Latin-1 (keine typografischen Sonderzeichen
   außerhalb davon), damit sie in der Zusammenfassung lesbar sind.
5. `pytest tests/test_weak_words_yaml.py` prüft die Liste; danach Eintrag in
   `CHANGELOG.md`.

## Abhängigkeiten aktualisieren

- `pyproject.toml` nennt die **erlaubten** Versionen, `requirements.txt` und
  `requirements-dev.txt` die **getesteten** (gepinnt). Ein Test prüft, dass
  beide zusammenpassen.
- Dependabot schlägt monatlich Updates vor. Ändert sich `requirements.txt`, die
  SBOM neu erzeugen und mit committen:

  ```bash
  ./scripts/generate_sbom.sh
  ```

- Die ruff-Version in `.pre-commit-config.yaml` an `requirements-dev.txt`
  angleichen.
- GitHub Actions sind auf feste Commits gepinnt (`@<sha> # vX.Y.Z`);
  Dependabot aktualisiert Hash und Kommentar gemeinsam. Neue Actions ebenso
  einbinden.
- Meldet pip-audit eine Schwachstelle, die betroffene Abhängigkeit sofort
  aktualisieren und ein neues Release erstellen – die Programmdateien enthalten
  die alte Version sonst weiter.

## Release erstellen

1. Version in `pyproject.toml` erhöhen (die einzige Stelle), Abschnitt in
   `CHANGELOG.md` ergänzen, SBOM neu erzeugen, nach `main` mergen.
2. Auf GitHub unter **Releases → Draft a new release** den Tag `v<Version>`
   auf `main` anlegen und veröffentlichen.
3. Der Workflow `.github/workflows/release.yml` baut die Programmdateien für
   Windows, macOS und Linux, das Python-Paket und die SBOM und hängt sie an
   das Release. Er bricht ab, wenn Tag und Version nicht zusammenpassen.
