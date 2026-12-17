# Quality assessment against ISO/IEC 25010:2023

As of version 4.0 (2026-12-17). The assessment covers the tool itself –
command line, window and ready-to-run programs – based on verifiable evidence
(tests, measurements, configuration in the repository). Update it with every
version that affects one of the characteristics.

**Legend:** ● fulfilled · ◐ largely fulfilled, known gap · ○ not fulfilled

## Overview

| Characteristic | Rating | Main open points |
| --- | --- | --- |
| Functional suitability | ◐ | Words hyphenated at a line break are not detected; no text recognition (OCR) |
| Performance efficiency | ● | Files are processed one after another |
| Compatibility | ◐ | No machine-readable output (CSV/JSON); rendering only checked automatically |
| Interaction capability | ◐ | Little screen-reader support (Tk) |
| Reliability | ● | – |
| Security | ● | Programs not code-signed; PDF libraries run without a sandbox |
| Maintainability | ● | – |
| Flexibility | ● | No package on PyPI; report languages defined in code |
| Safety | ● | The result remains an aid, not proof of completeness |

## Functional suitability – ◐

*Does the software do what it should?*

| Subcharacteristic | Rating | Evidence | Gaps |
| --- | --- | --- | --- |
| Completeness | ◐ | Counting, highlighting with comment, summary; about 470 terms with more than 1,700 spellings in German and English; umlaut transliterations | **Words hyphenated at a line break** (“ein-” / “fach”) are not found. Scanned pages without text are not checked (but reported). PDF only – a deliberate decision. |
| Correctness | ● | 121 tests with 100 % line and branch coverage; capacity tests compare every count with an independently computed expectation; on 20,000 random words the prefix tree yields the same matches as a plain regular expression; whole words only, longest term wins | – |
| Appropriateness | ● | Every highlight carries a concrete question (“How often exactly?”); 20 categories per language; summary in German or English | – |

## Performance efficiency – ●

*How fast and economical is it?*

| Subcharacteristic | Rating | Evidence | Gaps |
| --- | --- | --- | --- |
| Time behaviour | ● | Counting ~4 ms, highlighting ~55 ms per densely filled page (500 pages: 2 s and 28 s); search time independent of the size of the word list (`scripts/benchmark.py`, README) | Several files are processed one after another. |
| Resource utilisation | ● | Counting ~40 MB regardless of the number of matches; highlighting ~7.5 KB per highlight; small highlighted files thanks to shared appearance streams | With extremely many matches (100,000) ~900 MB. |
| Capacity | ● | Maximum quantities defined and tested (`tests/test_mengengeruest.py`): 500 pages, 100,000 highlights, 2,000 matches per page, 100 files, 30,000 spellings; input limits enforce 500 pages / 200 MB (configurable on the command line) | – |

## Compatibility – ◐

*Does it work well with other systems?*

| Subcharacteristic | Rating | Evidence | Gaps |
| --- | --- | --- | --- |
| Co-existence | ● | Runs locally without services or network; existing comments in the PDF are kept (test); encryption and permissions of the original are kept in the highlighted PDF (test) | – |
| Interoperability | ◐ | Standard highlights (`/Highlight`) with their own appearance so that all viewers show them alike; exit code for scripts; SBOM in the standard CycloneDX format | **No machine-readable output** (CSV/JSON) for spreadsheets or pipelines. Rendering only checked automatically (PDFium, qpdf), not manually in Acrobat or macOS Preview. |

## Interaction capability – ◐

*Can people use it well?*

| Subcharacteristic | Rating | Evidence | Gaps |
| --- | --- | --- | --- |
| Learnability | ● | English window with sensible defaults (languages, output folder `Documents/WeakWords`, fixed input limits); README with examples; two example documents | – |
| Operability | ● | Program without Python installation; window stays responsive during the analysis; progress bar; keyboard shortcuts (Ctrl+O, Ctrl+Shift+O, Ctrl+Enter) | – |
| User error protection | ◐ | Inputs are checked before starting; the tool's own result files are never analysed again, even if input and output folder are the same; input limits | Existing results are overwritten without asking. |
| Inclusivity | ◐ | Fully keyboard-operable; system font and colours | **Screen readers:** Tk exposes little information to screen readers. Log messages in the window are in German. |
| Self-descriptiveness | ● | Status line, log in the window, clear messages (e.g. “password-protected”, “x of y pages without text”) | – |

## Reliability – ●

*Does it run stably?*

| Subcharacteristic | Rating | Evidence | Gaps |
| --- | --- | --- | --- |
| Faultlessness | ● | 100 % coverage, mypy (strict), ruff; CI on Python 3.11 and 3.13; the program is built and started on Windows, macOS and Linux on every push | – |
| Availability | ● | Local tool without server or licence check | – |
| Fault tolerance | ● | An error in one file does not stop the others; damaged, password-protected and oversized PDFs are skipped with a clear message; invalid word lists are rejected on loading | An error on one page aborts the whole file. |
| Recoverability | ● | Results are written atomically: after an interruption there are no half-written files and older results stay unchanged (test); a repeated run produces the same result | – |

## Security – ●

*Is it protected against attacks and misuse?* Details: [SECURITY.md](../SECURITY.md).

| Subcharacteristic | Rating | Evidence | Gaps |
| --- | --- | --- | --- |
| Confidentiality | ● | No network access, no telemetry; documents never leave the computer; encryption of the original is kept | – |
| Integrity | ● | The original is never modified; document permissions are respected (if comments are forbidden, findings are only counted); word lists read with `yaml.safe_load` | The highlighted PDF is not sanitised (JavaScript, attachments remain) – documented. |
| Non-repudiation | ● | Releases with GitHub build provenance | – |
| Accountability | ● | Highlights carry the author “Weak-Words”; optional log file (`--log-file`); every change traceable in Git | – |
| Authenticity | ◐ | `SHA256SUMS` and provenance attestation per release; actions pinned to fixed commits | **Programs not code-signed** – Windows and macOS warn on the first start. |
| Resistance | ● | Input limits; pip-audit on every push and weekly; CodeQL; Dependabot; SBOM | PDFium and qpdf run in the same process without a sandbox. Dependabot security updates must be enabled in the repository settings. |

## Maintainability – ●

*Can it be changed easily?*

| Subcharacteristic | Rating | Evidence | Gaps |
| --- | --- | --- | --- |
| Modularity | ● | Separate modules for loading, search/highlighting, summary, processing, command line, window | – |
| Reusability | ● | Command line and window share the same processing (`processing.py`) | – |
| Analysability | ● | Type hints (mypy strict), logging, `CHANGELOG.md`, `CONTRIBUTING.md`, comments on non-obvious decisions | – |
| Modifiability | ● | Terms, variants and languages via YAML without code; version and dependencies each defined in one place (checked by tests); pre-commit | Report languages are defined in code. |
| Testability | ● | 124 tests including the window, capacity tests, benchmark script | – |

## Flexibility – ●

*Can it be adapted to other environments?*

| Subcharacteristic | Rating | Evidence | Gaps |
| --- | --- | --- | --- |
| Adaptability | ● | Custom word lists and languages, report language, input limits, highlighting can be switched off | – |
| Scalability | ● | Run time linear in the number of pages, independent of the list size; configurable limits | No parallel processing. |
| Installability | ● | Programs for Windows, macOS, Linux; `pip install .` with the commands `weakwords` and `weakwords-gui`; Python 3.11 to 3.13 | No package on PyPI. |
| Replaceability | ● | PDF libraries are encapsulated in two modules (switch from PyMuPDF in version 3.0 without changes for users) | – |

## Safety – ●

*Does it endanger people or the environment?* The tool does not control any
devices or processes. The risk is indirect: if someone relies on a “clean”
result for safety-critical requirements, overlooked vague wording can lead to
defects in the later product.

| Subcharacteristic | Rating | Evidence | Gaps |
| --- | --- | --- | --- |
| Operational constraint | ● | Tested maximum quantities; input limits enforce them | – |
| Risk identification | ● | Pages without text, password-protected and damaged PDFs are detected and reported | Words hyphenated at a line break are not detected (see functional suitability). |
| Fail safe | ● | On errors no half-written result files and exit code `1`; unchecked files are counted and reported, never shown as “0 matches” | – |
| Hazard warning | ● | The summary warns clearly if pages were not checked; the README states the limits of the analysis | – |

## Recommendations (by benefit)

1. **Detect words hyphenated at a line break** – closes the largest functional
   gap and lowers the safety risk of overlooked terms.
2. **CSV/JSON output** – for evaluations and checks in pipelines
   (e.g. “at most n weak words per page”).
3. **Code-sign the programs** (Windows Authenticode, Apple notarisation) –
   removes the start-up warnings; requires paid certificates.
4. **Process several files in parallel** – about 3–4× faster with many files.
5. **Confirmation before overwriting** existing results; English log messages.
6. **Check the rendering manually** in Acrobat Reader, macOS Preview and a
   browser once per release.
