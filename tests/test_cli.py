import logging
import runpy
import sys

import pymupdf
import pytest

import weakwords
from weakwords import cli
from weakwords.config import WEAK_WORDS_FILE, setup_logging
from weakwords.weak_words_loader import load_weak_words

TEXT = "This often works. Das ist oft einfach zu bedienen."


@pytest.fixture
def input_dir(tmp_path, make_pdf):
    folder = tmp_path / "input"
    folder.mkdir()
    make_pdf(TEXT, name="input/b.PDF")
    make_pdf(TEXT, name="input/a.pdf")
    (folder / "notiz.txt").write_text("oft", encoding="utf-8")
    (folder / "ordner.pdf").mkdir()
    return folder


def test_process_all_files_creates_marked_pdf_and_summary(input_dir, tmp_path, weak_words):
    output_dir = tmp_path / "neu" / "output"

    result = cli.process_all_files(input_dir, output_dir, weak_words, ["deutsch"])

    assert result == (2, 0)
    assert sorted(path.name for path in output_dir.iterdir()) == [
        "a_weak_words_findings_deutsch.pdf",
        "a_weak_words_marked.pdf",
        "b_weak_words_findings_deutsch.pdf",
        "b_weak_words_marked.pdf",
    ]
    with pymupdf.open(output_dir / "a_weak_words_marked.pdf") as document:
        assert len(list(document[0].annots())) == 2
    with pymupdf.open(output_dir / "a_weak_words_findings_deutsch.pdf") as document:
        assert "Gefundene Weak-Words insgesamt: 2" in document[0].get_text()


def test_process_all_files_without_marking(input_dir, tmp_path, weak_words):
    output_dir = tmp_path / "output"

    result = cli.process_all_files(
        input_dir, output_dir, weak_words, ["english", "deutsch"], apply_marking=False
    )

    assert result == (2, 0)
    assert sorted(path.name for path in output_dir.iterdir()) == [
        "a_weak_words_findings_english_deutsch.pdf",
        "b_weak_words_findings_english_deutsch.pdf",
    ]


def test_process_all_files_continues_after_error(input_dir, tmp_path, weak_words, caplog):
    (input_dir / "a.pdf").write_text("kein PDF", encoding="utf-8")
    output_dir = tmp_path / "output"

    result = cli.process_all_files(input_dir, output_dir, weak_words, ["deutsch"])

    assert result == (1, 1)
    assert "Fehler beim Verarbeiten der Datei a.pdf" in caplog.text
    assert (output_dir / "b_weak_words_marked.pdf").is_file()


def test_main_with_bundled_word_list(input_dir, tmp_path):
    output_dir = tmp_path / "output"
    log_file = tmp_path / "weak_words.log"

    exit_code = cli.main(
        ["-i", str(input_dir), "-o", str(output_dir), "--log-file", str(log_file), "-v"]
    )

    assert exit_code == 0
    assert len(list(output_dir.iterdir())) == 4
    assert logging.getLogger().level == logging.DEBUG
    assert "Fertig: 2 Datei(en) verarbeitet, 0 fehlgeschlagen." in log_file.read_text("utf-8")
    words = load_weak_words(WEAK_WORDS_FILE, ["english", "deutsch"])
    with pymupdf.open(output_dir / "a_weak_words_marked.pdf") as document:
        contents = [annotation.info["content"] for annotation in document[0].annots()]
    comments = {f"{w.term}: {w.comment}" for entries in words.values() for w in entries}
    assert len(contents) == 3
    assert set(contents) <= comments


def test_main_returns_error_for_failed_file(input_dir, tmp_path):
    (input_dir / "a.pdf").write_text("kein PDF", encoding="utf-8")
    assert cli.main(["-i", str(input_dir), "-o", str(tmp_path / "output")]) == 1


def test_main_rejects_missing_input_dir(tmp_path, capsys):
    assert cli.main(["-i", str(tmp_path / "fehlt")]) == 1
    assert "existiert nicht" in capsys.readouterr().err


@pytest.mark.parametrize(
    "arguments",
    [["-l", "klingonisch"], ["-w", "fehlt.yaml"]],
)
def test_main_reports_unloadable_word_list(input_dir, tmp_path, capsys, arguments):
    output_dir = tmp_path / "output"
    assert cli.main(["-i", str(input_dir), "-o", str(output_dir), *arguments]) == 1
    assert "Die Weak-Words konnten nicht geladen werden" in capsys.readouterr().err
    assert not output_dir.exists()


def test_version_option(capsys):
    with pytest.raises(SystemExit) as exit_info:
        cli.main(["--version"])
    assert exit_info.value.code == 0
    assert capsys.readouterr().out.strip() == f"weakwords {weakwords.__version__}"


def test_setup_logging_defaults_to_console_only():
    setup_logging()
    root = logging.getLogger()
    assert root.level == logging.INFO
    assert [type(handler) for handler in root.handlers] == [logging.StreamHandler]


def test_module_entry_point(input_dir, tmp_path, monkeypatch):
    output_dir = tmp_path / "output"
    monkeypatch.setattr(sys, "argv", ["weakwords", "-i", str(input_dir), "-o", str(output_dir)])

    with pytest.raises(SystemExit) as exit_info:
        runpy.run_module("weakwords", run_name="__main__")

    assert exit_info.value.code == 0
    assert len(list(output_dir.iterdir())) == 4
