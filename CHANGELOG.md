# Changelog

All notable changes to the Weak-Words Analysis Tool. The format follows
[Keep a Changelog](https://keepachangelog.com/en/1.1.0/); versions are
`MAJOR.MINOR`: major for incompatible changes (e.g. licence, invocation),
minor for new features and fixes.

This file is the only change history, including for the weak-word list.

## [Unreleased]

## [4.0] – 2026-12-17

### Breaking
- Duplicate spellings within one language now stop loading a word list
  (previously skipped silently) – affects custom YAML files.
- `highlight_weak_words_in_pdf` returns a `Findings` object instead of a tuple;
  `save_summary_as_pdf` expects it.
- `data/input/testdatei_b.pdf` was removed; results in `data/output` are no
  longer under version control.

### Added
- Donation link and QR code (README, “Sponsor” button on GitHub).
- Graphical window (`weakwords-gui`) for users without a command line;
  ready-to-run programs for Windows, macOS and Linux are attached to each
  GitHub release. The window is in English and writes to
  `Documents/WeakWords` in the home folder by default.
- Summary in German or English (`--report-language`); by default German as
  soon as German weak words are checked, otherwise English.
- Input limits: PDFs over 500 pages or 200 MB are skipped and reported
  (adjustable on the command line with `--max-pages` and `--max-megabytes`;
  0 = no limit).
- Security: weekly check for known vulnerabilities (pip-audit), code analysis
  with CodeQL, `SECURITY.md`; releases with `SHA256SUMS` and GitHub build
  provenance; GitHub Actions pinned to fixed commits.
- Keyboard shortcuts in the window (Ctrl+O, Ctrl+Shift+O, Ctrl+Enter).
- Quality assessment against ISO/IEC 25010 (`docs/quality-assessment.md`).
- English example document `data/input/testdatei_englisch.pdf` (replaces the
  identical copy `testdatei_b.pdf`).

### Fixed
- Pages without text (e.g. scanned) silently resulted in 0 matches; the log
  and the summary now warn and list the pages.
- Password-protected PDFs aborted with a technical error; there is now a
  clear message.
- For PDFs with restricted permissions the protection was removed and comments
  were added despite the restriction; encryption and permissions are now kept,
  and if the document forbids comments, findings are only counted.
- Results stored in the input folder were analysed again on the next run;
  the tool's own result files are now skipped.
- An interrupted write could leave half-written result files; results are now
  written atomically.

### Changed
- The version is defined only in `pyproject.toml`.
- Type hints throughout the package, checked with mypy (strict).
- pre-commit hooks, Dependabot, release workflow, `CONTRIBUTING.md` and issue
  templates.
- Repository documentation is in English.

## [3.1] – 2026-12-17

### Added
- Capacity tests with the maximum quantities (500 pages, 100,000 highlights,
  100 files, 30,000 spellings).
- Umlauts are also found in transliterated form (ae, oe, ue, ss).

### Fixed
- Terms containing “ß” were never found.

### Changed
- Search pattern built as a prefix tree: counting is about 8× faster and
  independent of the size of the word list.

## [3.0] – 2026-12-17

### Changed
- Replaced PyMuPDF with pypdfium2, pikepdf and reportlab; the licence is now
  **MIT** (up to 2.0: AGPL-3.0).

## [2.0] – 2026-12-16

### Added
- Extended weak-word list, revised categories, variants per term.
- Tests with 100 % coverage, ruff, SBOM (CycloneDX 1.7), CI with badges.

### Changed
- Much faster highlighting, smaller highlighted PDFs.

## [1.1] – 2025-02-01

### Added
- More terms in the weak-word list.

## [1.0] – 2025-01-13

- First version.

[4.0]: https://github.com/chrisoel/WeakWords/compare/e005ba2...v4.0
[3.1]: https://github.com/chrisoel/WeakWords/compare/cdd2d79...e005ba2
[3.0]: https://github.com/chrisoel/WeakWords/compare/v2.0...cdd2d79
[2.0]: https://github.com/chrisoel/WeakWords/compare/2b75753...v2.0
