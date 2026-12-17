# Weak-Words Analysis Tool

[![CI](https://github.com/chrisoel/WeakWords/actions/workflows/ci.yml/badge.svg)](https://github.com/chrisoel/WeakWords/actions/workflows/ci.yml)
[![Coverage](https://img.shields.io/badge/Coverage-100%25-brightgreen)](pyproject.toml)
[![Typprüfung](https://img.shields.io/badge/mypy-strict-blue)](pyproject.toml)

Das **Weak-Words Analysis Tool** ist ein Python-Tool zur automatisierten Analyse und Markierung von schwachen Begriffen (Weak-Words) in PDF-Dokumenten. Es hebt unklare oder vage Formulierungen hervor, um die Lesbarkeit und Klarheit von Dokumenten – etwa Anforderungen, Spezifikationen oder Angeboten – zu verbessern.

---

## 📜 Funktionsübersicht

- **Mehrsprachige Unterstützung**: Schwache Begriffe werden auf Deutsch und Englisch erkannt (zusammen rund 470 Begriffe mit über 1.700 Schreibweisen in 20 Kategorien je Sprache).
- **Automatisches Markieren**: Fundstellen werden im PDF hervorgehoben; jede Markierung trägt den erklärenden Kommentar des Begriffs.
- **Zusammenfassung**: Die Ergebnisse werden je Kategorie und Begriff in einer separaten PDF-Datei aufgelistet – auf Deutsch oder Englisch.
- **Oberfläche oder Kommandozeile**: Eine Programmdatei mit Fenster für Windows, macOS und Linux, ohne Python-Installation; für Automatisierung die Kommandozeile.
- **Präzise Treffer**: Es zählen nur ganze Wörter (kein Treffer für „oft“ in „Software“), der längste Begriff gewinnt („Einfach zu bedienen“ vor „Einfach“), und jede Textstelle wird genau einmal gezählt.
- **Umlaute in jeder Schreibweise**: „häufig“ wird auch als „haeufig“ oder „HAEUFIG“ erkannt, „größer“ auch als „groesser“, „grösser“ oder „GRÖSSER“.
- **Einfache Erweiterbarkeit**: Die Liste der Weak-Words liegt in einer YAML-Datei und kann um Begriffe, Varianten und Sprachen ergänzt werden.

---

## 🖥️ Programm mit Oberfläche (ohne Python)

Unter [Releases](https://github.com/chrisoel/WeakWords/releases) liegen fertige Programmdateien:

| System | Datei | Start |
| --- | --- | --- |
| Windows | `WeakWords-windows.zip` | entpacken, `WeakWords.exe` doppelklicken |
| macOS | `WeakWords-macos.zip` | entpacken, `WeakWords.app` per Rechtsklick → „Öffnen“ (beim ersten Start) |
| Linux | `WeakWords-linux.tar.gz` | entpacken, `./WeakWords` |

Im Fenster PDF-Dateien oder einen Ordner hinzufügen, Sprachen wählen und **Analyse starten**. Die Ergebnisse landen standardmäßig im Unterordner `weak_words_ergebnisse` neben den PDFs; **Ausgabeordner öffnen** zeigt sie an.

Die Programmdateien sind nicht signiert. Windows SmartScreen und macOS Gatekeeper warnen deshalb beim ersten Start („Weitere Informationen“ → „Trotzdem ausführen“ bzw. Rechtsklick → „Öffnen“).

Mit installiertem Python startet dieselbe Oberfläche über `python -m weakwords.gui` (bzw. `weakwords-gui` nach `pip install .`).

---

## ⚙️ Voraussetzungen (Kommandozeile)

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
| `-r`, `--report-language` | Sprache der Zusammenfassung (`deutsch`, `english`) | `deutsch`, wenn deutsche Weak-Words geprüft werden, sonst `english` |
| `-w`, `--weak-words-file` | eigene YAML-Datei mit Weak-Words | `weakwords/weak_words.yaml` |
| `--no-marking` | nur zählen, kein markiertes PDF erzeugen | aus |
| `--max-pages` | größere PDFs überspringen (`0` = unbegrenzt) | `500` |
| `--max-megabytes` | größere PDFs überspringen (`0` = unbegrenzt) | `200` |
| `--log-file` | Protokoll zusätzlich in eine Datei schreiben | aus |
| `-v`, `--verbose` | ausführliche Ausgabe | aus |

Beispiel – nur deutsche Begriffe, eigener Ordner:

```bash
python -m weakwords -i angebote -o ergebnis -l deutsch
```

Beispiel – englisches Dokument mit englischer Zusammenfassung:

```bash
python -m weakwords -l english
```

Im Ordner `data/input` liegen zwei Beispiele: `testdatei_a.pdf` (deutsch) und `testdatei_englisch.pdf` (englisch, mit deutschen Begriffen ohne Umlaute). Die Ergebnisse in `data/output` werden nicht versioniert.

Der Exit-Code ist `0`, wenn alle Dateien verarbeitet wurden, sonst `1`.

---

## ⚠️ Grenzen der Analyse

Das Werkzeug ist ein Hilfsmittel für die Durchsicht, kein Nachweis, dass ein Dokument frei von vagen Formulierungen ist:

- Es findet nur Begriffe aus der Liste – vage Aussagen in anderen Worten bleiben unentdeckt.
- **Am Zeilenende getrennte Wörter** („ein-“ / „fach“) werden derzeit nicht erkannt.
- **Seiten ohne Text** (z. B. gescannt) werden nicht geprüft; die Zusammenfassung und das Protokoll warnen dann ausdrücklich.
- Passwortgeschützte oder beschädigte PDFs werden übersprungen und gemeldet. Verbieten die Rechte eines Dokuments Kommentare, wird nur gezählt.

Eine Bewertung nach den Qualitätsmerkmalen der ISO/IEC 25010 steht in [docs/qualitaetsbewertung.md](docs/qualitaetsbewertung.md).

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
- Umlaute und „ß“ müssen nur einmal eingetragen werden: Die Ersatzschreibungen („ae“, „oe“, „ue“, „ss“) werden automatisch erkannt und demselben Begriff zugeordnet.
- Jede Schreibweise darf je Sprache nur einmal vorkommen; sonst bricht das Laden mit einer Meldung ab, die beide Begriffe nennt. Kommt sie in mehreren geladenen Sprachen vor (z. B. „Robust“), zählt sie für die zuerst genannte Sprache.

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

Wie man Begriffe ergänzt, Abhängigkeiten aktualisiert und ein Release erstellt, steht in [CONTRIBUTING.md](CONTRIBUTING.md); Änderungen in [CHANGELOG.md](CHANGELOG.md).

```bash
pip install -r requirements-dev.txt
pre-commit install
```

| Aufgabe | Befehl |
| --- | --- |
| Tests mit Coverage (100 % Zeilen und Zweige sind Pflicht) | `pytest` (ohne Bildschirm: `xvfb-run -a pytest`) |
| Linter | `ruff check .` |
| Formatierung | `ruff format .` |
| Typprüfung (strict) | `mypy` |
| Alle Prüfungen vor dem Commit | `pre-commit run --all-files` |
| Bekannte Schwachstellen prüfen | `pip-audit -r requirements.txt -r requirements-dev.txt` |
| Programmdatei bauen | `pip install pyinstaller && python scripts/build_executable.py` |
| SBOM neu erzeugen | `./scripts/generate_sbom.sh` |
| Performance messen | `python scripts/benchmark.py [Seitenzahlen ...]` |
| Mengengerüst-Tests (Höchstmengen, ~1 Minute) | `pytest -m mengengeruest --no-cov` |

Die Tests der Oberfläche brauchen tkinter (bei Python von python.org dabei; unter Linux ggf. Paket `python3-tk`). Die Tests prüfen auch die mitgelieferte YAML-Datei (keine doppelten Begriffe, nur darstellbare Zeichen), ob die SBOM zu `requirements.txt` passt und ob `requirements*.txt` genau die in `pyproject.toml` erlaubten Abhängigkeiten pinnen. Die Version steht nur in `pyproject.toml`. Dieselben Schritte laufen in GitHub Actions (`.github/workflows/ci.yml`). Die Coverage-Tabelle jedes Laufs steht dort in der Job-Zusammenfassung. Das Coverage-Badge oben ist ein fester Wert: Er gilt, weil `fail_under = 100` in `pyproject.toml` die CI bei geringerer Abdeckung fehlschlagen lässt, und muss angepasst werden, falls diese Schwelle geändert wird.

---

## ⏱️ Performance

Gemessen mit `python scripts/benchmark.py 1 10 50 200 500` (Python 3.13, 4 Kerne, Linux). Die Test-PDFs sind volle A4-Seiten mit rund 365 Treffern je Seite – weit dichter als ein typisches Dokument, die Werte sind also eine Obergrenze.

| Seiten | Treffer | Zählen | Markieren | je Seite | Zusammenfassung | Eingabe | Markiert |
| ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 1 | 367 | 0,02 s | 0,06 s | 57 ms | 0,01 s | 3 KB | 29 KB |
| 10 | 3.600 | 0,06 s | 0,48 s | 48 ms | 0,03 s | 26 KB | 211 KB |
| 50 | 17.956 | 0,30 s | 2,09 s | 42 ms | 0,09 s | 128 KB | 1.008 KB |
| 200 | 71.882 | 0,71 s | 8,92 s | 45 ms | 0,40 s | 512 KB | 3.985 KB |
| 500 | 179.686 | 2,06 s | 27,60 s | 55 ms | 0,97 s | 1.278 KB | 9.910 KB |

- Die Laufzeit wächst linear mit der Seitenzahl. Das Laden der Liste und der Aufbau des Suchmusters kosten einmalig rund 140 ms.
- Das Suchmuster ist als Präfixbaum aufgebaut; die Suchzeit hängt daher kaum von der Größe der Wortliste ab (30.000 Schreibweisen: ~1 ms je Seite).
- Gegenüber Version 2.x mit PyMuPDF ist das Markieren bei gleicher Eingabe rund 13× schneller (200 Seiten: 118 s → 9 s), und markierte PDFs sind rund 85 % kleiner (200 Seiten: 25 MB → 4 MB).
- `tests/test_performance.py` sichert das ab, ohne Zeiten zu messen: Die Textanalyse läuft einmal pro Seite, gleich große Markierungen teilen sich einen Darstellungsstrom, und die Ausgabe wird komprimiert gespeichert.

### Mengengerüst

Für diese Höchstmengen ist das Tool ausgelegt und getestet (`tests/test_mengengeruest.py`, in der CI als eigener Job):

| Größe | Höchstmenge | Geprüfte Grenzwerte |
| --- | ---: | --- |
| Seiten je Dokument | 500 | Zählen < 50 ms, Markieren < 250 ms je Seite |
| Markierungen je Dokument | 100.000 | Speicher < 150 MB + 12 KB je Markierung |
| Treffer je Seite | 2.000 | alle Markierungen vorhanden und korrekt platziert |
| PDF-Dateien je Lauf | 100 | alle verarbeitet, Zusammenfassungen vollständig |
| Schreibweisen in der Wortliste | 30.000 | Suchmuster < 5 s, Suche < 20 ms je Seite |

Die Tests prüfen zusätzlich, dass jede Trefferzahl exakt stimmt: Die erwartete Zahl wird unabhängig aus dem Text berechnet, aus dem das Test-PDF erzeugt wurde. Die Grenzwerte haben großzügigen Abstand zu den gemessenen Werten (z. B. Markieren ~40 ms je Seite, ~7,5 KB Speicher je Markierung), damit langsamere CI-Rechner sie nicht reißen.

Größter Speicherverbraucher sind die Markierungen: pikepdf hält sie bis zum Speichern im Arbeitsspeicher. 100.000 Markierungen brauchen daher rund 900 MB; ein typisches Dokument mit einigen tausend Markierungen kommt mit unter 100 MB aus. Nur zählen (`--no-marking`) braucht unabhängig von der Trefferzahl rund 40 MB.

---

## 🔒 Sicherheit

- Alles läuft lokal, ohne Netzwerkzugriffe; Dokumente verlassen den Rechner nicht.
- PDFs über 500 Seiten oder 200 MB werden übersprungen (Grenzen änderbar), damit einzelne Dateien den Rechner nicht auslasten.
- **Das markierte PDF wird nicht bereinigt:** Es ist eine Kopie des Originals; enthaltenes JavaScript, eingebettete Dateien oder Links bleiben erhalten.
- Abhängigkeiten werden bei jedem Push und wöchentlich mit pip-audit auf bekannte Schwachstellen geprüft, der Code mit CodeQL.
- Releases enthalten `SHA256SUMS` und einen Herkunftsnachweis von GitHub (`gh attestation verify <Datei> --repo chrisoel/WeakWords`).

Schwachstellen bitte vertraulich melden, siehe [SECURITY.md](SECURITY.md).

---

## 📦 SBOM

Unter [`sbom/weakwords.cdx.json`](sbom/weakwords.cdx.json) liegt eine Software Bill of Materials im Format **CycloneDX 1.7** (JSON). Sie beschreibt die Laufzeit-Abhängigkeiten aus `requirements.txt` einschließlich aller transitiven Pakete, ihrer Lizenzen und Abhängigkeitsbeziehungen. Nach jeder Änderung an `requirements.txt` oder der Projektversion muss sie mit `./scripts/generate_sbom.sh` neu erzeugt werden; ein Test schlägt sonst fehl. Jedes Release enthält die SBOM zusätzlich als Datei.

---

## ☕ Unterstützen

Das Tool ist kostenlos und bleibt es. Wenn es dir geholfen hat und du meine Arbeit
wertschätzen möchtest: **[buymeacoffee.com/choebs](https://buymeacoffee.com/choebs)**

<a href="https://buymeacoffee.com/choebs"><img src="medien/qr-buymeacoffee.png"
alt="QR-Code zu buymeacoffee.com/choebs" width="160"></a>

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

Die Programmdateien enthalten zusätzlich den Python-Interpreter (PSF-Lizenz), Tcl/Tk (BSD-artig) und den Startcode von PyInstaller (GPL-2.0 mit ausdrücklicher Ausnahme für so gebaute Programme); keine davon schränkt die MIT-Lizenz dieses Projekts ein.
