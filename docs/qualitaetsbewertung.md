# Qualitätsbewertung nach ISO/IEC 25010:2023

Stand: Version 3.2 (17.12.2026). Bewertet wird das Werkzeug selbst –
Kommandozeile, Oberfläche und Programmdateien – anhand nachprüfbarer Belege
(Tests, Messungen, Konfiguration im Repository). Bei jeder Version, die eines
der Merkmale berührt, aktualisieren.

**Legende:** ● erfüllt · ◐ weitgehend erfüllt, bekannte Lücke · ○ nicht erfüllt

## Übersicht

| Merkmal | Bewertung | Wichtigste offene Punkte |
| --- | --- | --- |
| Funktionale Eignung | ◐ | Silbentrennung am Zeilenende wird nicht erkannt; keine Texterkennung (OCR) |
| Leistungseffizienz | ● | Dateien werden nacheinander verarbeitet |
| Kompatibilität | ◐ | Keine maschinenlesbare Ausgabe (CSV/JSON); Darstellung nur automatisiert geprüft |
| Interaktionsfähigkeit | ◐ | Oberfläche nur Deutsch; Bildschirmleser kaum unterstützt (Tk) |
| Zuverlässigkeit | ● | – |
| Sicherheit (Security) | ● | Programmdateien nicht signiert; PDF-Bibliotheken laufen ohne Sandbox |
| Wartbarkeit | ● | – |
| Flexibilität | ● | Kein Paket auf PyPI; Berichtssprachen im Code |
| Betriebssicherheit (Safety) | ● | Ergebnis bleibt ein Hilfsmittel, kein Vollständigkeitsnachweis |

## Funktionale Eignung – ◐

*Tut die Software, was sie soll?*

| Teilmerkmal | Bewertung | Belege | Lücken |
| --- | --- | --- | --- |
| Vollständigkeit | ◐ | Zählen, Markieren mit Kommentar, Zusammenfassung; rund 470 Begriffe mit über 1.700 Schreibweisen in Deutsch und Englisch; Umlaut-Ersatzschreibungen | **Getrennte Wörter am Zeilenende** („ein-“ / „fach“) werden nicht gefunden. Gescannte Seiten ohne Text werden nicht geprüft (aber gemeldet). Nur PDF – bewusste Entscheidung. |
| Korrektheit | ● | 121 Tests mit 100 % Zeilen- und Zweigabdeckung; Mengengerüst-Tests vergleichen jede Trefferzahl mit einer unabhängig berechneten Erwartung; Präfixbaum liefert auf 20.000 Zufallswörtern dieselben Treffer wie ein einfacher regulärer Ausdruck; nur ganze Wörter, längster Begriff gewinnt | – |
| Angemessenheit | ● | Jede Markierung trägt eine konkrete Rückfrage („Wie oft genau?“); 20 Kategorien je Sprache; Zusammenfassung auf Deutsch oder Englisch | – |

## Leistungseffizienz – ●

*Wie schnell und sparsam arbeitet sie?*

| Teilmerkmal | Bewertung | Belege | Lücken |
| --- | --- | --- | --- |
| Zeitverhalten | ● | Zählen ~4 ms, Markieren ~55 ms je dicht beschriebener Seite (500 Seiten: 2 s bzw. 28 s); Suchzeit unabhängig von der Größe der Wortliste (`scripts/benchmark.py`, README) | Mehrere Dateien werden nacheinander verarbeitet. |
| Ressourcenverbrauch | ● | Zählen ~40 MB unabhängig von der Trefferzahl; Markieren ~7,5 KB je Markierung; markierte Dateien klein durch gemeinsame Darstellungsströme | Bei extrem vielen Treffern (100.000) ~900 MB. |
| Kapazität | ● | Höchstmengen definiert und getestet (`tests/test_mengengeruest.py`): 500 Seiten, 100.000 Markierungen, 2.000 Treffer je Seite, 100 Dateien, 30.000 Schreibweisen; Eingabegrenzen erzwingen 500 Seiten / 200 MB (änderbar) | – |

## Kompatibilität – ◐

*Verträgt sie sich mit anderen Systemen?*

| Teilmerkmal | Bewertung | Belege | Lücken |
| --- | --- | --- | --- |
| Koexistenz | ● | Läuft lokal ohne Dienste oder Netz; vorhandene Kommentare im PDF bleiben erhalten (Test); Verschlüsselung und Rechte des Originals bleiben im markierten PDF erhalten (Test) | – |
| Interoperabilität | ◐ | Standard-Markierungen (`/Highlight`) mit eigener Darstellung, damit alle Programme sie gleich zeigen; Exit-Code für Skripte; SBOM im Standardformat CycloneDX | **Keine maschinenlesbare Ausgabe** (CSV/JSON) für Tabellen oder Pipelines. Darstellung nur automatisiert (PDFium, qpdf) geprüft, nicht manuell in Acrobat oder macOS Vorschau. |

## Interaktionsfähigkeit – ◐

*Können Menschen sie gut bedienen?*

| Teilmerkmal | Bewertung | Belege | Lücken |
| --- | --- | --- | --- |
| Erlernbarkeit | ● | Fenster mit sinnvollen Vorgaben (Sprachen, Ausgabeordner neben den PDFs); README mit Beispielen; zwei Beispieldokumente | – |
| Bedienbarkeit | ● | Programmdatei ohne Python-Installation; Fenster bleibt während der Analyse bedienbar; Fortschrittsbalken; Tastenkürzel (Strg+O, Strg+Umschalt+O, Strg+Enter) | – |
| Schutz vor Bedienfehlern | ◐ | Eingaben werden vor dem Start geprüft; eigene Ergebnisdateien werden nie erneut analysiert, auch wenn Ein- und Ausgabeordner gleich sind; Eingabegrenzen | Vorhandene Ergebnisse werden ohne Rückfrage überschrieben. |
| Inklusivität | ◐ | Vollständig per Tastatur bedienbar; Systemschrift und -farben | **Bildschirmleser:** Tk stellt kaum Informationen für Bildschirmleser bereit. Oberfläche nur auf Deutsch. |
| Selbstbeschreibungsfähigkeit | ● | Statuszeile, Protokoll im Fenster, verständliche Meldungen (z. B. „mit einem Passwort geschützt“, „x von y Seiten ohne Text“) | – |

## Zuverlässigkeit – ●

*Läuft sie stabil?*

| Teilmerkmal | Bewertung | Belege | Lücken |
| --- | --- | --- | --- |
| Fehlerfreiheit | ● | 100 % Abdeckung, mypy (strict), ruff; CI unter Python 3.11 und 3.13; Programmdatei wird bei jedem Push auf Windows, macOS und Linux gebaut und gestartet | – |
| Verfügbarkeit | ● | Lokales Werkzeug ohne Server oder Lizenzprüfung | – |
| Fehlertoleranz | ● | Fehler in einer Datei brechen die übrigen nicht ab; beschädigte, passwortgeschützte und zu große PDFs werden mit klarer Meldung übersprungen; ungültige Wortlisten werden beim Laden abgewiesen | Ein Fehler auf einer Seite bricht die ganze Datei ab. |
| Wiederherstellbarkeit | ● | Ergebnisse werden atomar geschrieben: nach einem Abbruch gibt es keine halben Dateien, ältere Ergebnisse bleiben unverändert (Test); erneuter Lauf liefert dasselbe Ergebnis | – |

## Sicherheit (Security) – ●

*Ist sie gegen Angriffe und Missbrauch geschützt?* Details: [SECURITY.md](../SECURITY.md).

| Teilmerkmal | Bewertung | Belege | Lücken |
| --- | --- | --- | --- |
| Vertraulichkeit | ● | Keine Netzwerkzugriffe, keine Telemetrie; Dokumente verlassen den Rechner nicht; Verschlüsselung des Originals bleibt erhalten | – |
| Integrität | ● | Das Original wird nie verändert; Rechte des Dokuments werden respektiert (verbietet es Kommentare, wird nur gezählt); Wortlisten mit `yaml.safe_load` | Das markierte PDF wird nicht bereinigt (JavaScript, Anhänge bleiben) – dokumentiert. |
| Nichtabstreitbarkeit | ● | Releases mit GitHub-Herkunftsnachweis (Build-Provenance) | – |
| Verantwortlichkeit | ● | Markierungen tragen den Autor „Weak-Words“; Protokoll optional als Datei (`--log-file`); jede Änderung über Git nachvollziehbar | – |
| Authentizität | ◐ | `SHA256SUMS` und Herkunftsnachweis je Release; Actions auf feste Commits gepinnt | **Programmdateien nicht signiert** – Windows und macOS warnen beim ersten Start. |
| Widerstandsfähigkeit | ● | Eingabegrenzen; pip-audit bei jedem Push und wöchentlich; CodeQL; Dependabot; SBOM | PDFium und qpdf laufen ohne Sandbox im selben Prozess. Dependabot-Sicherheitsupdates müssen in den Repository-Einstellungen aktiviert werden. |

## Wartbarkeit – ●

*Lässt sie sich gut ändern?*

| Teilmerkmal | Bewertung | Belege | Lücken |
| --- | --- | --- | --- |
| Modularität | ● | Getrennte Module für Laden, Suche/Markieren, Zusammenfassung, Verarbeitung, Kommandozeile, Oberfläche | – |
| Wiederverwendbarkeit | ● | Kommandozeile und Oberfläche nutzen dieselbe Verarbeitung (`processing.py`) | – |
| Analysierbarkeit | ● | Typangaben (mypy strict), Protokollierung, `CHANGELOG.md`, `CONTRIBUTING.md`, Kommentare zu nicht offensichtlichen Entscheidungen | – |
| Änderbarkeit | ● | Begriffe, Varianten und Sprachen per YAML ohne Code; Version und Abhängigkeiten je an einer Stelle (Tests prüfen das); pre-commit | Berichtssprachen stehen im Code. |
| Testbarkeit | ● | 121 Tests inkl. Oberfläche, Mengengerüst-Tests, Benchmark-Skript | – |

## Flexibilität – ●

*Lässt sie sich an andere Umgebungen anpassen?*

| Teilmerkmal | Bewertung | Belege | Lücken |
| --- | --- | --- | --- |
| Anpassbarkeit | ● | Eigene Wortlisten und Sprachen, Berichtssprache, Eingabegrenzen, Markieren abschaltbar | – |
| Skalierbarkeit | ● | Laufzeit linear in der Seitenzahl, unabhängig von der Listengröße; Grenzen konfigurierbar | Keine parallele Verarbeitung. |
| Installierbarkeit | ● | Programmdateien für Windows, macOS, Linux; `pip install .` mit den Befehlen `weakwords` und `weakwords-gui`; Python 3.11 bis 3.13 | Kein Paket auf PyPI. |
| Austauschbarkeit | ● | PDF-Bibliotheken sind hinter zwei Modulen gekapselt (Wechsel von PyMuPDF in Version 3.0 ohne Änderung der Bedienung) | – |

## Betriebssicherheit (Safety) – ●

*Gefährdet sie Menschen oder Umwelt?* Das Werkzeug steuert keine Geräte oder
Prozesse. Das Risiko ist mittelbar: Verlässt sich jemand bei
sicherheitskritischen Anforderungen auf ein „sauberes“ Ergebnis, können
übersehene vage Formulierungen zu Fehlern im späteren Produkt führen.

| Teilmerkmal | Bewertung | Belege | Lücken |
| --- | --- | --- | --- |
| Betriebsgrenzen | ● | Getestete Höchstmengen; Eingabegrenzen erzwingen sie | – |
| Risikoerkennung | ● | Seiten ohne Text, passwortgeschützte und beschädigte PDFs werden erkannt und gemeldet | Getrennte Wörter am Zeilenende werden nicht erkannt (siehe Funktionale Eignung). |
| Ausfallsicheres Verhalten (Fail-safe) | ● | Bei Fehlern keine halben Ergebnisdateien und Exit-Code `1`; nicht geprüfte Dateien werden gezählt und gemeldet, nie als „0 Treffer“ ausgegeben | – |
| Gefahrenwarnung | ● | Zusammenfassung warnt deutlich, wenn Seiten nicht geprüft wurden; README nennt die Grenzen der Analyse | – |

## Empfehlungen (nach Nutzen)

1. **Silbentrennung am Zeilenende erkennen** – schließt die größte funktionale
   Lücke und senkt das Safety-Risiko übersehener Begriffe.
2. **CSV/JSON-Ausgabe** – für Auswertungen und Prüfungen in Pipelines
   (z. B. „höchstens n Weak-Words je Seite“).
3. **Code-Signatur der Programmdateien** (Windows Authenticode, Apple
   Notarisierung) – entfernt die Warnungen beim Start; kostenpflichtige
   Zertifikate nötig.
4. **Mehrere Dateien parallel verarbeiten** – etwa 3–4× schneller bei vielen Dateien.
5. **Oberfläche auf Englisch** und Rückfrage vor dem Überschreiben vorhandener
   Ergebnisse.
6. **Darstellung manuell prüfen** in Acrobat Reader, macOS Vorschau und einem
   Browser, einmal je Release.
