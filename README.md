# Weak-Words Analysis Tool

[![CI](https://github.com/chrisoel/WeakWords/actions/workflows/ci.yml/badge.svg)](https://github.com/chrisoel/WeakWords/actions/workflows/ci.yml)
[![Coverage](https://img.shields.io/badge/Coverage-100%25-brightgreen)](pyproject.toml)
[![Type checking](https://img.shields.io/badge/mypy-strict-blue)](pyproject.toml)

The **Weak-Words Analysis Tool** finds and highlights weak words – vague or imprecise wording – in PDF documents such as requirements, specifications or proposals, so that they can be made clearer.

---

## 📜 Features

- **Two languages**: weak words are detected in German and English (about 470 terms with more than 1,700 spellings in 20 categories per language).
- **Highlighting**: every finding is highlighted in the PDF and carries an explanatory comment (“How often exactly?”).
- **Summary**: a separate PDF lists the findings per category and term – in German or English.
- **Window or command line**: a ready-to-run program with a window for Windows, macOS and Linux (no Python required), plus a command line for automation.
- **Precise matches**: only whole words count (no match for “oft” in “Software”), the longest term wins (“Einfach zu bedienen” over “Einfach”), and every passage is counted exactly once.
- **Umlauts in any spelling**: “häufig” is also found as “haeufig” or “HAEUFIG”, “größer” also as “groesser”, “grösser” or “GRÖSSER”.
- **Easy to extend**: the word list is a YAML file; terms, variants and languages can be added without changing code.

---

## 🖥️ Program with a window (no Python needed)

Ready-to-run programs are attached to each [release](https://github.com/chrisoel/WeakWords/releases):

| System | File | Start |
| --- | --- | --- |
| Windows | `WeakWords-windows.zip` | unzip, double-click `WeakWords.exe` |
| macOS | `WeakWords-macos.zip` | unzip, right-click `WeakWords.app` → “Open” (first start only) |
| Linux | `WeakWords-linux.tar.gz` | unpack, run `./WeakWords` |

In the window, add PDF files or a folder, choose the languages and click **Start analysis**. The results are written to `Documents/WeakWords` in your home folder (or `WeakWords` in the home folder if there is no `Documents` folder); you can choose another output folder, and **Open output folder** shows the results. The window uses the default input limits (500 pages, 200 MB per PDF); only the command line can change them. Shortcuts: Ctrl+O adds files, Ctrl+Shift+O a folder, Ctrl+Enter starts the analysis.

The programs are not code-signed, so Windows SmartScreen and macOS Gatekeeper warn on the first start (“More info” → “Run anyway”, or right-click → “Open”). Each release contains `SHA256SUMS` and a GitHub build provenance attestation to verify the files (see [Security](#-security)).

With Python installed, the same window starts with `python -m weakwords.gui` (or `weakwords-gui` after `pip install .`).

---

## ⚙️ Requirements (command line)

- Python 3.11 or newer
- The packages from `requirements.txt`:
  - `pypdfium2` (reads text and character positions, based on PDFium)
  - `pikepdf` (writes the highlights, based on qpdf)
  - `reportlab` (creates the summary)
  - `pyyaml` (loads the weak words)

```bash
pip install -r requirements.txt
```

---

## 🚀 Usage

Put PDF files into `data/input` and run in the project folder:

```bash
python -m weakwords
```

For each input file, `data/output` receives:

- `<name>_weak_words_marked.pdf` – the document with highlighted weak words
- `<name>_weak_words_findings_<languages>.pdf` – the summary

Options:

| Option | Meaning | Default |
| --- | --- | --- |
| `-i`, `--input-dir` | folder with the PDFs | `data/input` |
| `-o`, `--output-dir` | folder for the results | `data/output` |
| `-l`, `--languages` | languages of the word list | `english deutsch` |
| `-r`, `--report-language` | language of the summary (`deutsch`, `english`) | `deutsch` if German weak words are checked, otherwise `english` |
| `-w`, `--weak-words-file` | your own YAML word list | `weakwords/weak_words.yaml` |
| `--no-marking` | count only, do not write a highlighted PDF | off |
| `--max-pages` | skip larger PDFs (`0` = no limit) | `500` |
| `--max-megabytes` | skip larger PDFs (`0` = no limit) | `200` |
| `--log-file` | also write the log to this file | off |
| `-v`, `--verbose` | detailed output | off |

Example – German terms only, custom folders:

```bash
python -m weakwords -i proposals -o results -l deutsch
```

Example – English document with an English summary:

```bash
python -m weakwords -l english
```

`data/input` contains two examples: `testdatei_a.pdf` (German) and `testdatei_englisch.pdf` (English, plus German terms written without umlauts). Results in `data/output` are not under version control.

The exit code is `0` if all files were processed, otherwise `1`. Log messages are in German.

---

## ⚠️ Limits of the analysis

The tool supports a review; it does not prove that a document is free of vague wording:

- It only finds terms from the list – vague statements in other words go unnoticed.
- **Words hyphenated at a line break** (“ein-” / “fach”) are currently not detected.
- **Pages without text** (e.g. scanned) are not checked; the summary and the log then show an explicit warning.
- Password-protected or damaged PDFs are skipped and reported. If a document's permissions forbid comments, findings are counted but not highlighted.

An assessment against the quality characteristics of ISO/IEC 25010 is available in [docs/quality-assessment.md](docs/quality-assessment.md).

---

## 🗂️ Customising the weak words

The terms are defined in [`weakwords/weak_words.yaml`](weakwords/weak_words.yaml):

```yaml
english:
  Vague conditions:
    Where applicable: "When is it 'applicable'? No clear use cases."
    If possible:
      comment: "What does 'possible' mean? Under what conditions?"
      variants: ["Where possible", "When possible"]
```

- A term is given either directly with its comment or with `comment` and `variants`.
- `variants` holds inflected forms, abbreviations and synonyms; their matches are counted under the term.
- The search ignores case and line breaks inside multi-word terms.
- Umlauts and “ß” only need to be entered once: the transliterations (“ae”, “oe”, “ue”, “ss”) are recognised automatically and assigned to the same term.
- Each spelling may appear only once per language; otherwise loading stops with a message naming both entries. If a spelling appears in several loaded languages (e.g. “Robust”), it counts for the language listed first.
- Comments must only use Latin-1 characters so that they can be shown in the summary.

Categories (English; the German list has the same structure):

| Category | Examples |
| --- | --- |
| Ambiguity in timing or frequency | often, sometimes, frequently |
| Approximate terms | approximately, roughly, about |
| Unclear functional description | supports, handles, processes |
| Non-binding modal verbs and probabilities | might, may, could |
| Lack of commitment | intends to, plans to, aims to |
| Unspecific qualifiers and open-ended lists | etc., and/or, for example |
| Indefinite quantities | some, certain, partly |
| Universal quantifiers and absolute statements | all, every, always |
| Subjective evaluations | efficient, effective, fast |
| Hedges, fillers and intensifiers | somewhat, relatively, overall |
| Generalized or undefined outcomes | improves, increases, reduces |
| Comparisons without baseline | better, faster, higher |
| Vague conditions | as needed, if possible, where applicable |
| Unclear actors and responsibilities | end-user, user, customer |
| Unclear references | see above, as above, above-mentioned |
| Placeholders and open points | TBD, TODO, open issue |
| Buzzwords without technical meaning | state-of-the-art, cutting-edge, robust |
| Unclear behavior description | responds appropriately, fails gracefully, behaves correctly |
| Non-measurable success factors | improved performance, better security, high quality |
| Vague statements about usability | user-friendly, intuitive, easy to use |

---

## 🧪 Development

How to add terms, update dependencies and publish a release is described in [CONTRIBUTING.md](CONTRIBUTING.md); changes are listed in [CHANGELOG.md](CHANGELOG.md).

```bash
pip install -r requirements-dev.txt
pre-commit install
```

| Task | Command |
| --- | --- |
| Tests with coverage (100 % lines and branches required) | `pytest` (without a display: `xvfb-run -a pytest`) |
| Linter | `ruff check .` |
| Formatting | `ruff format .` |
| Type checking (strict) | `mypy` |
| All checks before a commit | `pre-commit run --all-files` |
| Check for known vulnerabilities | `pip-audit -r requirements.txt -r requirements-dev.txt` |
| Build the program | `pip install pyinstaller && python scripts/build_executable.py` |
| Regenerate the SBOM | `./scripts/generate_sbom.sh` |
| Measure performance | `python scripts/benchmark.py [page counts ...]` |
| Capacity tests (maximum quantities, ~1 minute) | `pytest -m mengengeruest --no-cov` |

The window tests need tkinter (included with Python from python.org; on Linux possibly the package `python3-tk`). The tests also check the bundled YAML file (no duplicate terms, only printable characters), that the SBOM matches `requirements.txt`, and that `requirements*.txt` pin exactly the dependencies allowed in `pyproject.toml`. The version is defined only in `pyproject.toml`. The same steps run in GitHub Actions (`.github/workflows/ci.yml`), where each run's coverage table appears in the job summary. The coverage badge above is a fixed value: it holds because `fail_under = 100` in `pyproject.toml` fails CI on lower coverage, and must be changed if that threshold changes.

---

## ⏱️ Performance

Measured with `python scripts/benchmark.py 1 10 50 200 500` (Python 3.13, 4 cores, Linux). The test PDFs are full A4 pages with about 365 matches per page – far denser than a typical document, so the values are an upper bound.

| Pages | Matches | Counting | Highlighting | per page | Summary | Input | Highlighted |
| ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 1 | 367 | 0.02 s | 0.06 s | 57 ms | 0.01 s | 3 KB | 29 KB |
| 10 | 3,600 | 0.06 s | 0.48 s | 48 ms | 0.03 s | 26 KB | 211 KB |
| 50 | 17,956 | 0.30 s | 2.09 s | 42 ms | 0.09 s | 128 KB | 1,008 KB |
| 200 | 71,882 | 0.71 s | 8.92 s | 45 ms | 0.40 s | 512 KB | 3,985 KB |
| 500 | 179,686 | 2.06 s | 27.60 s | 55 ms | 0.97 s | 1,278 KB | 9,910 KB |

- Run time grows linearly with the number of pages. Loading the list and building the search pattern takes about 140 ms once.
- The search pattern is built as a prefix tree, so search time hardly depends on the size of the word list (30,000 spellings: ~1 ms per page).
- Compared with version 2.x (PyMuPDF), highlighting the same input is about 13× faster (200 pages: 118 s → 9 s) and highlighted PDFs are about 85 % smaller (200 pages: 25 MB → 4 MB).
- `tests/test_performance.py` safeguards this without measuring time: text analysis runs once per page, highlights of equal size share one appearance stream, and the output is saved compressed.

### Capacity

The tool is designed and tested for these maximum quantities (`tests/test_mengengeruest.py`, a separate CI job):

| Quantity | Maximum | Verified limits |
| --- | ---: | --- |
| Pages per document | 500 | counting < 50 ms, highlighting < 250 ms per page |
| Highlights per document | 100,000 | memory < 150 MB + 12 KB per highlight |
| Matches per page | 2,000 | all highlights present and correctly placed |
| PDF files per run | 100 | all processed, summaries complete |
| Spellings in the word list | 30,000 | search pattern < 5 s, search < 20 ms per page |

The tests also check that every count is exact: the expected number is computed independently from the text the test PDF was generated from. The limits leave generous headroom over the measured values (e.g. highlighting ~40 ms per page, ~7.5 KB memory per highlight) so that slower CI machines do not fail them.

Highlights are the largest memory consumer: pikepdf keeps them in memory until saving. 100,000 highlights therefore need about 900 MB; a typical document with a few thousand highlights stays below 100 MB. Counting only (`--no-marking`) needs about 40 MB regardless of the number of matches.

---

## 🔒 Security

- Everything runs locally without network access; documents never leave the computer.
- PDFs over 500 pages or 200 MB are skipped (limits configurable on the command line) so that single files cannot exhaust the computer.
- **The highlighted PDF is not sanitised:** it is a copy of the original; any JavaScript, embedded files or links remain.
- Dependencies are checked for known vulnerabilities with pip-audit on every push and weekly; the code is analysed with CodeQL.
- Releases include `SHA256SUMS` and a GitHub build provenance attestation (`gh attestation verify <file> --repo chrisoel/WeakWords`).

Please report vulnerabilities privately, see [SECURITY.md](SECURITY.md).

---

## 📦 SBOM

[`sbom/weakwords.cdx.json`](sbom/weakwords.cdx.json) is a software bill of materials in **CycloneDX 1.7** (JSON). It describes the runtime dependencies from `requirements.txt` including all transitive packages, their licences and dependency relationships. After every change to `requirements.txt` or the project version it must be regenerated with `./scripts/generate_sbom.sh`; otherwise a test fails. Every release also contains the SBOM as a file.

---

## ☕ Support

The tool is free and will stay free. If it helped you and you would like to support my work: **[buymeacoffee.com/choebs](https://buymeacoffee.com/choebs)**

<a href="https://buymeacoffee.com/choebs"><img src="medien/qr-buymeacoffee.png"
alt="QR code for buymeacoffee.com/choebs" width="160"></a>

---

## License

Since version 3.0 this project is licensed under the [MIT License](LICENSE).

Up to and including version 2.0 the project used PyMuPDF and was licensed under the GNU Affero General Public License (AGPL-3.0); the AGPL continues to apply to those versions.

The runtime dependencies use permissive licences:

| Package | Licence |
| --- | --- |
| pypdfium2 (with PDFium) | BSD-3-Clause / Apache-2.0 |
| pikepdf (with qpdf) | MPL-2.0 (qpdf: Apache-2.0) |
| reportlab | BSD |
| PyYAML | MIT |

The MPL-2.0 of pikepdf only applies to changes to pikepdf itself, not to code that uses it. The SBOM contains the complete list of packages and their licences.

The programs additionally contain the Python interpreter (PSF licence), Tcl/Tk (BSD-style) and the PyInstaller bootloader (GPL-2.0 with an explicit exception for programs built with it); none of them restricts the MIT licence of this project.
