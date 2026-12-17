# Contributing

Thanks for contributing! This page describes the recurring tasks.
Questions and suggestions are welcome as an [issue](https://github.com/chrisoel/WeakWords/issues/new/choose).

## Setup

```bash
python -m venv .venv
source .venv/bin/activate        # Windows: .venv\Scripts\activate
pip install -r requirements-dev.txt
pre-commit install               # ruff and mypy then run before every commit
```

The window tests need tkinter (included with Python from python.org; on
Debian/Ubuntu install `python3-tk`). Without a display, run them with
`xvfb-run -a pytest`.

## Before every commit

```bash
pre-commit run --all-files   # formatting, ruff, mypy, YAML/TOML
pytest                       # 100 % line and branch coverage required
```

New features need tests; so far there is no untestable code in this project
(no `pragma: no cover` except for a missing display in the tests). New
features and fixes go into the “Unreleased” section or the next version in
`CHANGELOG.md`.

The user-facing texts (window, log messages, German report) and the code
comments are in German; the repository documentation is in English.

## Project layout

| Module | Purpose |
| --- | --- |
| `weakwords/weak_words_loader.py` | load and validate the YAML list, `normalize()` |
| `weakwords/pdf_processor.py` | search pattern (prefix tree), count and highlight matches |
| `weakwords/summary_generator.py` | summary PDF (German/English) |
| `weakwords/processing.py` | process several files (shared by CLI and window) |
| `weakwords/cli.py`, `weakwords/gui.py` | command line and window |
| `tests/test_mengengeruest.py` | capacity tests (`pytest -m mengengeruest --no-cov`) |

## Adding weak words

1. Add the term to `weakwords/weak_words.yaml` in the right language and
   category, with a comment phrased as the question to the author
   (“How often exactly?”). Inflected forms and abbreviations go into `variants`.
2. Enter umlauts only once – “haeufig” is found for “häufig” automatically.
3. Each spelling may appear only once per language; otherwise loading stops
   with a message naming both entries.
4. Use only Latin-1 characters in comments so that they can be shown in the
   summary.
5. `pytest tests/test_weak_words_yaml.py` checks the list; then add an entry to
   `CHANGELOG.md`.

## Updating dependencies

- `pyproject.toml` lists the **allowed** versions, `requirements.txt` and
  `requirements-dev.txt` the **tested** ones (pinned). A test checks that both
  match.
- Dependabot proposes updates monthly. When `requirements.txt` changes,
  regenerate the SBOM and commit it:

  ```bash
  ./scripts/generate_sbom.sh
  ```

- Keep the ruff version in `.pre-commit-config.yaml` in line with
  `requirements-dev.txt`.
- GitHub Actions are pinned to fixed commits (`@<sha> # vX.Y.Z`); Dependabot
  updates hash and comment together. Add new actions the same way.
- If pip-audit reports a vulnerability, update the affected dependency right
  away and publish a new release – otherwise the programs keep shipping the old
  version.

## Publishing a release

1. Increase the version in `pyproject.toml` (the only place), add a section to
   `CHANGELOG.md`, regenerate the SBOM, merge into `main`.
2. On GitHub, create and publish the tag `v<version>` on `main` under
   **Releases → Draft a new release**.
3. The workflow `.github/workflows/release.yml` builds the programs for
   Windows, macOS and Linux, the Python package and the SBOM, and attaches them
   to the release. It stops if tag and version do not match.
