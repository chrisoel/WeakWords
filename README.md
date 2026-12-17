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
  - `pypdfium2` (Text und Zeichenpositionen lesen, auf Basis von PDFium)
  - `pikepdf` (Markierungen schreiben, auf Basis von qpdf)
  - `reportlab` (Zusammenfassung erzeugen)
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

Gemessen mit `python scripts/benchmark.py 1 10 50 200 500` (Python 3.13, 4 Kerne, Linux). Die Test-PDFs sind volle A4-Seiten mit rund 365 Treffern je Seite – weit dichter als ein typisches Dokument, die Werte sind also eine Obergrenze.

| Seiten | Treffer | Zählen | Markieren | je Seite | Zusammenfassung | Eingabe | Markiert |
| ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 1 | 365 | 0,05 s | 0,10 s | 100 ms | 0,01 s | 3 KB | 29 KB |
| 10 | 3.545 | 0,33 s | 0,95 s | 95 ms | 0,04 s | 26 KB | 208 KB |
| 50 | 17.699 | 1,74 s | 3,77 s | 75 ms | 0,12 s | 128 KB | 996 KB |
| 200 | 70.854 | 7,19 s | 17,13 s | 86 ms | 0,45 s | 512 KB | 3.934 KB |
| 500 | 177.084 | 17,03 s | 41,01 s | 82 ms | 1,19 s | 1.278 KB | 9.779 KB |

- Die Laufzeit wächst linear mit der Seitenzahl. Das Laden der Liste und der Aufbau des Suchmusters kosten einmalig rund 120 ms.
- Gegenüber Version 2.x mit PyMuPDF ist das Markieren bei gleicher Eingabe rund 7× schneller (200 Seiten: 118 s → 17 s), und markierte PDFs sind rund 85 % kleiner (200 Seiten: 25 MB → 3,9 MB).
- `tests/test_performance.py` sichert das ab, ohne Zeiten zu messen: Die Textanalyse läuft einmal pro Seite, gleich große Markierungen teilen sich einen Darstellungsstrom, und die Ausgabe wird komprimiert gespeichert.

---

## 📦 SBOM

Unter [`sbom/weakwords.cdx.json`](sbom/weakwords.cdx.json) liegt eine Software Bill of Materials im Format **CycloneDX 1.7** (JSON). Sie beschreibt die Laufzeit-Abhängigkeiten aus `requirements.txt` einschließlich aller transitiven Pakete, ihrer Lizenzen und Abhängigkeitsbeziehungen. Nach jeder Änderung an `requirements.txt` oder der Projektversion muss sie mit `./scripts/generate_sbom.sh` neu erzeugt werden.

---

## Lizenz

Dieses Projekt steht ab Version 3.0 unter der [MIT-Lizenz](LICENSE).

Bis einschließlich Version 2.0 nutzte das Projekt PyMuPDF und stand unter der GNU Affero General Public License (AGPL-3.0). Für diese Versionen gilt weiterhin die AGPL.

Die Laufzeit-Abhängigkeiten stehen unter permissiven Lizenzen:

| Paket | Lizenz |
| --- | --- |
| pypdfium2 (mit PDFium) | BSD-3-Clause / Apache-2.0 |
| pikepdf (mit qpdf) | MPL-2.0 (qpdf: Apache-2.0) |
| reportlab | BSD |
| PyYAML | MIT |

Die MPL-2.0 von pikepdf gilt nur für Änderungen an pikepdf selbst, nicht für Code, der pikepdf verwendet. Die vollständige Liste aller Pakete samt Lizenzen enthält die SBOM.
