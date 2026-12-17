# Sicherheit

## Unterstützte Versionen

Sicherheitskorrekturen gibt es nur für die jeweils neueste Version. Die
Programmdateien enthalten ihre Bibliotheken fest eingebaut; eine Lücke in
PDFium oder qpdf ist dort erst mit einem neuen Release behoben. Bitte daher
immer die aktuelle Version von der [Release-Seite](https://github.com/chrisoel/WeakWords/releases)
verwenden.

## Schwachstelle melden

Bitte **kein öffentliches Issue** anlegen. Stattdessen vertraulich über
**Security → Report a vulnerability** in diesem Repository melden
(GitHub Private Vulnerability Reporting). Hilfreich sind betroffene Version,
Betriebssystem und – falls möglich – eine Beispieldatei ohne vertrauliche
Inhalte. Eine erste Rückmeldung erfolgt in der Regel innerhalb einer Woche.

## Sicherheitsmodell

- Das Werkzeug arbeitet **vollständig lokal**: keine Netzwerkzugriffe, keine
  Telemetrie. Dokumente verlassen den Rechner nicht.
- Eingabe-PDFs gelten als **nicht vertrauenswürdig**. Sie werden von PDFium
  (Lesen) und qpdf (Schreiben) verarbeitet; Updates dieser Bibliotheken werden
  über Dependabot und eine wöchentliche Prüfung mit pip-audit zeitnah eingespielt.
- **Grenzen für die Eingabe** (Standard: 500 Seiten, 200 MB je PDF) verhindern,
  dass einzelne Dateien den Rechner auslasten; zu große Dateien werden
  übersprungen und gemeldet.
- Das **markierte PDF wird nicht bereinigt**: Es ist eine Kopie des Originals
  mit zusätzlichen Markierungen. Enthält das Original JavaScript, eingebettete
  Dateien oder Links, sind diese auch in der Kopie enthalten.
- Weak-Words-Listen werden mit `yaml.safe_load` gelesen und können keinen Code
  ausführen.
- Die Programmdateien sind nicht signiert. Ihre Echtheit lässt sich über die
  Datei `SHA256SUMS` und den Herkunftsnachweis von GitHub prüfen:

  ```bash
  gh attestation verify WeakWords-windows.zip --repo chrisoel/WeakWords
  ```
