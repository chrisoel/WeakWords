# Änderungsprotokoll

Alle nennenswerten Änderungen am Weak-Words Analysis Tool. Das Format folgt
[Keep a Changelog](https://keepachangelog.com/de/1.1.0/), die Versionen sind
`MAJOR.MINOR`: Major bei inkompatiblen Änderungen (z. B. Lizenz, Aufruf),
Minor bei neuen Funktionen und Korrekturen.

Diese Datei ist die einzige Änderungshistorie, auch für die Weak-Words-Liste.

## [Unveröffentlicht]

## [4.0] – 2026-12-17

### Inkompatibel
- Doppelte Schreibweisen innerhalb einer Sprache brechen das Laden einer
  Wortliste ab (vorher still übersprungen) – betrifft eigene YAML-Dateien.
- `highlight_weak_words_in_pdf` gibt ein `Findings`-Objekt statt eines Tupels
  zurück; `save_summary_as_pdf` erwartet es.
- `data/input/testdatei_b.pdf` entfällt, Ergebnisse in `data/output` werden
  nicht mehr versioniert.

### Neu
- Spendenlink und QR-Code (README, „Sponsor“-Knopf auf GitHub).
- Grafische Oberfläche (`weakwords-gui`) für Anwender ohne Kommandozeile;
  fertige Programmdateien für Windows, macOS und Linux hängen am GitHub-Release.
- Zusammenfassung auf Deutsch oder Englisch (`--report-language`); ohne Angabe
  Deutsch, sobald deutsche Weak-Words geprüft werden, sonst Englisch.
- Grenzen für die Eingabe: PDFs über 500 Seiten oder 200 MB werden übersprungen
  und gemeldet (`--max-pages`, `--max-megabytes`, im Fenster einstellbar;
  0 = unbegrenzt).
- Sicherheit: wöchentliche Prüfung auf bekannte Schwachstellen (pip-audit),
  Code-Analyse mit CodeQL, `SECURITY.md`; Releases mit `SHA256SUMS` und
  GitHub-Herkunftsnachweis; GitHub Actions auf feste Commits gepinnt.
- Tastenkürzel in der Oberfläche (Strg+O, Strg+Umschalt+O, Strg+Enter).
- Qualitätsbewertung nach ISO/IEC 25010 (`docs/qualitaetsbewertung.md`).
- Englisches Beispieldokument `data/input/testdatei_englisch.pdf` (ersetzt die
  inhaltsgleiche Kopie `testdatei_b.pdf`).

### Behoben
- Seiten ohne Text (z. B. gescannt) ergaben stillschweigend 0 Treffer; jetzt
  warnen Protokoll und Zusammenfassung und nennen die Seiten.
- Passwortgeschützte PDFs brachen mit einem technischen Fehler ab; jetzt
  klare Meldung.
- Bei PDFs mit Rechte-Einschränkung wurde der Schutz entfernt und trotz
  Verbot markiert; jetzt bleiben Verschlüsselung und Rechte erhalten, und
  verbietet das Dokument Kommentare, wird nur gezählt.
- Lagen Ergebnisse im Eingabeordner, wurden sie beim nächsten Lauf erneut
  analysiert; eigene Ergebnisdateien werden jetzt übersprungen.
- Ein Abbruch beim Schreiben konnte halbe Ergebnisdateien hinterlassen; jetzt
  wird atomar geschrieben.

### Geändert
- Die Version steht nur noch in `pyproject.toml`.
- Ergebnisse in `data/output` werden nicht mehr versioniert.
- Typangaben im gesamten Paket, geprüft mit mypy (strict).
- pre-commit-Hooks, Dependabot, Release-Workflow, `CONTRIBUTING.md` und
  Vorlagen für Issues.

## [3.1] – 2026-12-17

### Neu
- Mengengerüst-Tests mit den Höchstmengen (500 Seiten, 100.000 Markierungen,
  100 Dateien, 30.000 Schreibweisen).
- Umlaute werden auch in Ersatzschreibung gefunden (ae, oe, ue, ss).

### Behoben
- Begriffe mit „ß“ wurden nie gefunden.

### Geändert
- Suchmuster als Präfixbaum: Zählen rund 8× schneller, unabhängig von der
  Größe der Wortliste.

## [3.0] – 2026-12-17

### Geändert
- PyMuPDF durch pypdfium2, pikepdf und reportlab ersetzt; Lizenz ist jetzt
  **MIT** (bis 2.0 AGPL-3.0).

## [2.0] – 2026-12-16

### Neu
- Weak-Words-Liste erweitert, Kategorien überarbeitet, Varianten je Begriff.
- Tests mit 100 % Abdeckung, ruff, SBOM (CycloneDX 1.7), CI mit Badges.

### Geändert
- Markieren deutlich schneller, markierte PDFs kleiner.

## [1.1] – 2025-02-01

### Neu
- Weitere Begriffe in der Weak-Words-Liste.

## [1.0] – 2025-01-13

- Erste Version.

[4.0]: https://github.com/chrisoel/WeakWords/compare/e005ba2...v4.0
[3.1]: https://github.com/chrisoel/WeakWords/compare/cdd2d79...e005ba2
[3.0]: https://github.com/chrisoel/WeakWords/compare/v2.0...cdd2d79
[2.0]: https://github.com/chrisoel/WeakWords/compare/2b75753...v2.0
