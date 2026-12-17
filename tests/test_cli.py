import logging
import runpy
import sys

import pytest
from pdf_helpers import read_annotations, read_text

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


def test_main_writes_report_in_requested_language(input_dir, tmp_path):
    output_dir = tmp_path / "output"
    arguments = ["-i", str(input_dir), "-o", str(output_dir), "--no-marking"]

    assert cli.main([*arguments, "-l", "english"]) == 0
    assert cli.main([*arguments, "-l", "english", "deutsch"]) == 0
    assert cli.main([*arguments, "-l", "deutsch", "-r", "english"]) == 0

    def summary(suffix):
        return read_text(output_dir / f"a_weak_words_findings_{suffix}.pdf")[0]

    assert "Weak words found in total: 1" in summary("english")
    assert "Gefundene Weak-Words insgesamt: 3" in summary("english_deutsch")
    assert "Weak words found in total: 2" in summary("deutsch")


def test_main_applies_limits(input_dir, tmp_path, capsys):
    output_dir = tmp_path / "output"
    arguments = ["-i", str(input_dir), "-o", str(output_dir)]

    assert cli.main([*arguments, "--max-pages", "0", "--max-megabytes", "0"]) == 0
    assert cli.main([*arguments, "--max-megabytes", "200", "--max-pages", "0"]) == 0
    capsys.readouterr()
    small_limit = [*arguments, "--max-megabytes", "0", "--max-pages", "1"]
    assert cli.main(small_limit) == 0  # beide Testdateien haben eine Seite


@pytest.mark.parametrize("value", ["-1", "viele"])
def test_main_rejects_invalid_limit(capsys, value):
    with pytest.raises(SystemExit):
        cli.main(["--max-pages", value])
    assert f"ganze Zahl ab 0 erwartet, nicht '{value}'" in capsys.readouterr().err


def test_main_rejects_unknown_report_language(capsys):
    with pytest.raises(SystemExit):
        cli.main(["-r", "klingonisch"])
    assert "invalid choice" in capsys.readouterr().err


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
    contents = [a.content for a in read_annotations(output_dir / "a_weak_words_marked.pdf")]
    comments = {f"{w.term}: {w.comment}" for entries in words.values() for w in entries}
    assert len(contents) == 3
    assert set(contents) <= comments


def test_main_continues_after_failed_file(input_dir, tmp_path, capsys):
    (input_dir / "a.pdf").write_text("kein PDF", encoding="utf-8")
    output_dir = tmp_path / "output"

    assert cli.main(["-i", str(input_dir), "-o", str(output_dir)]) == 1
    log = capsys.readouterr().err
    assert "Datei a.pdf übersprungen: Das PDF kann nicht gelesen werden" in log
    assert "Fertig: 1 Datei(en) verarbeitet, 1 fehlgeschlagen." in log
    assert (output_dir / "b_weak_words_marked.pdf").is_file()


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
