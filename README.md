# Weak-Words Analysis Tool

[![CI](https://github.com/chrisoel/WeakWords/actions/workflows/ci.yml/badge.svg)](https://github.com/chrisoel/WeakWords/actions/workflows/ci.yml)
[![Coverage](https://img.shields.io/badge/Coverage-100%25-brightgreen)](pyproject.toml)

Das **Weak-Words Analysis Tool** ist ein Python-Tool zur automatisierten Analyse und Markierung von schwachen Begriffen (Weak-Words) in PDF-Dokumenten. Es hebt unklare oder vage Formulierungen hervor, um die Lesbarkeit und Klarheit von Dokumenten – etwa Anforderungen, Spezifikationen oder Angeboten – zu verbessern.

---

## 📜 Funktionsübersicht

- **Mehrsprachige Unterstützung**: Schwache Begriffe werden auf Deutsch und Englisch erkannt (zusammen rund 470 Begriffe mit über 1.700 Schreibweisen in 20 Kategorien je Sprache).
- **Automatisches Markieren**: Fundstellen werden im PDF hervorgehoben; jede Markierung trägt den erklärenden Kommentar des Begriffs.
- **Zusammenfassung**: Die Ergebnisse werden je Kategorie und Begriff in einer separaten PDF-Datei aufgelistet.
- **Präzise Treffer**: Es zählen nur ganze Wörter (kein Treffer für „oft“ in „Software“), der längste Begriff gewinnt („Einfach zu bedienen“ vor „Einfach“), und jede Textstelle wird genau einmal gezählt.
- **Einfache Erweiterbarkeit**: Die Liste der Weak-Words liegt in einer YAML-Datei und kann um Begriffe, Varianten und Sprachen ergänzt werden.

---

## ⚙️ Voraussetzungen

- Python 3.11 oder höher
- Die Python-Pakete aus `requirements.txt`:
  - `pymupdf` (PDF-Verarbeitung)
  - `pyyaml` (Laden der Weak-Words)

```bash
pip install -r requirements.txt
```

---

## 🚀 Verwendung

PDF-Dateien in `data/input` ablegen und im Projektordner ausführen:

```bash
python -m weakwords
```

Je Eingabedatei entstehen in `data/output`:

- `<name>_weak_words_marked.pdf` – das Dokument mit markierten Weak-Words
- `<name>_weak_words_findings_<sprachen>.pdf` – die Zusammenfassung

Optionen:

| Option | Bedeutung | Standard |
| --- | --- | --- |
| `-i`, `--input-dir` | Ordner mit den PDFs | `data/input` |
| `-o`, `--output-dir` | Ordner für die Ergebnisse | `data/output` |
| `-l`, `--languages` | Sprachen der Weak-Words-Liste | `english deutsch` |
| `-w`, `--weak-words-file` | eigene YAML-Datei mit Weak-Words | `weakwords/weak_words.yaml` |
| `--no-marking` | nur zählen, kein markiertes PDF erzeugen | aus |
| `--log-file` | Protokoll zusätzlich in eine Datei schreiben | aus |
| `-v`, `--verbose` | ausführliche Ausgabe | aus |

Beispiel – nur deutsche Begriffe, eigener Ordner:

```bash
python -m weakwords -i angebote -o ergebnis -l deutsch
```

Der Exit-Code ist `0`, wenn alle Dateien verarbeitet wurden, sonst `1`.

---

## 🗂️ Weak-Words anpassen

Die Begriffe stehen in [`weakwords/weak_words.yaml`](weakwords/weak_words.yaml):

```yaml
deutsch:
  Vage Bedingungen:
    Bei Bedarf: "Wann wird es benötigt? Keine klaren Kriterien."
    In der Regel:
      comment: "Welche Ausnahmen gibt es und was gilt dann?"
      variants: ["i. d. R.", "i.d.R."]
```

- Ein Begriff ist entweder direkt mit seinem Kommentar oder mit `comment` und `variants` angegeben.
- `variants` nimmt flektierte Formen, Abkürzungen und Synonyme auf; Treffer werden unter dem Begriff gezählt.
- Die Suche ignoriert Groß-/Kleinschreibung und Zeilenumbrüche innerhalb mehrteiliger Begriffe.
- Jede Schreibweise darf je Sprache nur einmal vorkommen. Kommt sie in mehreren geladenen Sprachen vor (z. B. „Robust“), zählt sie für die zuerst genannte Sprache.

Kategorien (deutsch; die englische Liste ist analog aufgebaut):

| Kategorie | Beispiele |
| --- | --- |
| Unbestimmte Zeit- und Häufigkeitsangaben | oft, zeitnah, so bald wie möglich |
| Ungefähre Angaben | circa, nahezu, bis zu |
| Unklare Funktionsbeschreibung | unterstützt, ermöglicht, sicherstellen |
| Unverbindliche Modalverben und Wahrscheinlichkeiten | könnte, sollte, gegebenenfalls |
| Fehlende Verbindlichkeit | beabsichtigt, angestrebt, nach Möglichkeit |
| Unbestimmte Qualifikatoren und Aufzählungen | usw., zum Beispiel, angemessen |
| Unbestimmte Mengenangaben | einige, mehrere, größtenteils |
| Universalquantoren und absolute Aussagen | alle, immer, nie |
| Subjektive Bewertungen | schnell, einfach, zuverlässig |
| Abschwächungen, Füllwörter und Verstärker | relativ, eigentlich, sehr |
| Verallgemeinerte oder undefinierte Ergebnisse | verbessert, reduziert, steigert |
| Vergleiche ohne Bezugsgröße | besser, schneller, möglichst |
| Vage Bedingungen | bei Bedarf, in der Regel, im Idealfall |
| Unklare Akteure und Verantwortlichkeiten | man, Benutzer, Stakeholder |
| Unklare Verweise | siehe oben, wie besprochen |
| Platzhalter und offene Punkte | TBD, TODO, noch offen |
| Schlagwörter ohne technische Aussage | innovativ, nahtlos, State-of-the-art |
| Unklare Verhaltensbeschreibung | korrekt, wie erwartet, reibungslos |
| Nicht messbare Erfolgsfaktoren | hohe Verfügbarkeit, kurze Antwortzeiten |
| Schwache Aussagen über Benutzerfreundlichkeit | benutzerfreundlich, intuitiv |

---

## 🧪 Entwicklung

```bash
pip install -r requirements-dev.txt
```

| Aufgabe | Befehl |
| --- | --- |
| Tests mit Coverage (100 % Zeilen und Zweige sind Pflicht) | `pytest` |
| Linter | `ruff check .` |
| Formatierung | `ruff format .` |
| SBOM neu erzeugen | `./scripts/generate_sbom.sh` |
| Performance messen | `python scripts/benchmark.py [Seitenzahlen ...]` |

Die Tests prüfen auch die mitgelieferte YAML-Datei (keine doppelten Begriffe, nur darstellbare Zeichen) und ob die SBOM zu `requirements.txt` passt. Dieselben Schritte laufen in GitHub Actions (`.github/workflows/ci.yml`). Die Coverage-Tabelle jedes Laufs steht dort in der Job-Zusammenfassung. Das Coverage-Badge oben ist ein fester Wert: Er gilt, weil `fail_under = 100` in `pyproject.toml` die CI bei geringerer Abdeckung fehlschlagen lässt, und muss angepasst werden, falls diese Schwelle geändert wird.

---

## ⏱️ Performance

Gemessen mit `python scripts/benchmark.py 1 10 50 200 500` (Python 3.13, 4 Kerne, Linux). Die Test-PDFs sind volle A4-Seiten mit rund 670 Wörtern und 190 Treffern je Seite – deutlich dichter als ein typisches Dokument, die Werte sind also eine Obergrenze.

| Seiten | Treffer | Zählen | Markieren | je Seite | Zusammenfassung | Eingabe | Markiert |
| ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 1 | 199 | 0,03 s | 0,15 s | 152 ms | 0,11 s | 2 KB | 79 KB |
| 10 | 1.892 | 0,19 s | 1,59 s | 159 ms | 0,17 s | 19 KB | 411 KB |
| 50 | 9.368 | 1,15 s | 8,35 s | 167 ms | 0,12 s | 94 KB | 944 KB |
| 200 | 37.410 | 4,10 s | 34,15 s | 171 ms | 0,12 s | 375 KB | 2.838 KB |
| 500 | 93.767 | 10,92 s | 84,98 s | 170 ms | 0,16 s | 942 KB | 6.648 KB |

- Die Laufzeit wächst linear mit der Seitenzahl. Das Laden der Liste und der Aufbau des Suchmusters kosten einmalig rund 130 ms.
- Den Großteil der Markierzeit verbraucht PyMuPDF beim Anlegen der Markierungen; dieser Anteil wächst mit der Zahl der Treffer pro Seite.
- Gegenüber Version 2.0 ist das Markieren etwa doppelt so schnell (500 Seiten: 185 s → 85 s), und markierte PDFs sind rund 90 % kleiner (200 Seiten: 27 MB → 2,8 MB). Die Ergebnisse sind identisch.
- `tests/test_performance.py` sichert das ab, ohne Zeiten zu messen: Die Textanalyse läuft einmal pro Seite, gleiche Teiltreffer werden pro Seite nur einmal gesucht, und die Ausgabe wird komprimiert gespeichert.

---

## 📦 SBOM

Unter [`sbom/weakwords.cdx.json`](sbom/weakwords.cdx.json) liegt eine Software Bill of Materials im Format **CycloneDX 1.7** (JSON). Sie beschreibt die Laufzeit-Abhängigkeiten aus `requirements.txt` einschließlich aller transitiven Pakete, ihrer Lizenzen und Abhängigkeitsbeziehungen. Nach jeder Änderung an `requirements.txt` oder der Projektversion muss sie mit `./scripts/generate_sbom.sh` neu erzeugt werden.

---

## Lizenzhinweis

Dieses Projekt verwendet das Modul [PyMuPDF](https://pymupdf.readthedocs.io/), das unter der [GNU Affero General Public License (AGPL)](https://www.gnu.org/licenses/agpl-3.0.de.html) lizenziert ist. Durch die Nutzung dieses Moduls unterliegt auch dieses Projekt den Bestimmungen der AGPL. Bitte beachten Sie die Lizenzbedingungen für weitere Informationen.
