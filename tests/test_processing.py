from pathlib import Path

import pikepdf
from pdf_helpers import read_annotations, read_text

from weakwords import processing
from weakwords.pdf_processor import InputLimits
from weakwords.processing import OutputOptions, find_pdf_files, process_files

TEXT = "This often works. Das ist oft einfach zu bedienen."


def make_input(tmp_path, make_pdf):
    folder = tmp_path / "input"
    folder.mkdir()
    make_pdf(TEXT, name="input/b.PDF")
    make_pdf(TEXT, name="input/a.pdf")
    (folder / "notiz.txt").write_text("oft", encoding="utf-8")
    (folder / "ordner.pdf").mkdir()
    return folder


def test_find_pdf_files_sorted_and_only_files(tmp_path, make_pdf):
    folder = make_input(tmp_path, make_pdf)
    assert [path.name for path in find_pdf_files(folder)] == ["a.pdf", "b.PDF"]


def test_output_options_names_and_report_language(tmp_path):
    options = OutputOptions(tmp_path, ("english", "deutsch"))
    assert options.marked_pdf(Path("x/bericht.pdf")) == tmp_path / "bericht_weak_words_marked.pdf"
    assert options.summary_pdf(Path("bericht.pdf")).name == (
        "bericht_weak_words_findings_english_deutsch.pdf"
    )
    assert options.summary_language == "deutsch"
    assert OutputOptions(tmp_path, ("english",)).summary_language == "english"
    assert OutputOptions(tmp_path, ("deutsch",), report_language="english").summary_language == (
        "english"
    )


def test_process_files_creates_marked_pdf_and_summary(tmp_path, make_pdf, weak_words):
    files = find_pdf_files(make_input(tmp_path, make_pdf))
    output_dir = tmp_path / "neu" / "output"
    progress = []

    result = process_files(
        files,
        weak_words,
        OutputOptions(output_dir, ("deutsch",)),
        lambda *event: progress.append(event),
    )

    assert result == (2, 0)
    assert progress == [(1, 2, files[0], True), (2, 2, files[1], True)]
    assert sorted(path.name for path in output_dir.iterdir()) == [
        "a_weak_words_findings_deutsch.pdf",
        "a_weak_words_marked.pdf",
        "b_weak_words_findings_deutsch.pdf",
        "b_weak_words_marked.pdf",
    ]
    assert len(read_annotations(output_dir / "a_weak_words_marked.pdf")) == 2
    summary = read_text(output_dir / "a_weak_words_findings_deutsch.pdf")
    assert "Gefundene Weak-Words insgesamt: 2" in summary[0]


def test_process_files_without_marking_and_in_english(tmp_path, make_pdf, weak_words):
    files = find_pdf_files(make_input(tmp_path, make_pdf))
    output_dir = tmp_path / "output"
    options = OutputOptions(
        output_dir, ("english", "deutsch"), apply_marking=False, report_language="english"
    )

    assert process_files(files, weak_words, options) == (2, 0)
    assert sorted(path.name for path in output_dir.iterdir()) == [
        "a_weak_words_findings_english_deutsch.pdf",
        "b_weak_words_findings_english_deutsch.pdf",
    ]
    summary = read_text(output_dir / "a_weak_words_findings_english_deutsch.pdf")
    assert "Weak words found in total: 2" in summary[0]


def test_process_files_continues_after_error(tmp_path, make_pdf, weak_words, caplog):
    folder = make_input(tmp_path, make_pdf)
    (folder / "a.pdf").write_text("kein PDF", encoding="utf-8")
    output_dir = tmp_path / "output"
    progress = []

    result = process_files(
        find_pdf_files(folder),
        weak_words,
        OutputOptions(output_dir, ("deutsch",)),
        lambda done, total, path, ok: progress.append((path.name, ok)),
    )

    assert result == (1, 1)
    assert progress == [("a.pdf", False), ("b.PDF", True)]
    assert "Datei a.pdf übersprungen: Das PDF kann nicht gelesen werden" in caplog.text
    assert (output_dir / "b_weak_words_marked.pdf").is_file()


def test_process_files_skips_files_over_the_limits(tmp_path, make_pdf, weak_words, caplog):
    small = make_pdf("oft", name="klein.pdf")
    large = make_pdf("oft", "oft", name="gross.pdf")
    options = OutputOptions(tmp_path / "output", ("deutsch",), limits=InputLimits(max_pages=1))

    assert process_files([large, small], weak_words, options) == (1, 1)
    assert "Datei gross.pdf übersprungen: Das PDF hat 2 Seiten" in caplog.text
    assert "Traceback" not in caplog.text
    assert sorted(path.name for path in (tmp_path / "output").iterdir()) == [
        "klein_weak_words_findings_deutsch.pdf",
        "klein_weak_words_marked.pdf",
    ]


def test_find_pdf_files_ignores_own_results(tmp_path, make_pdf, weak_words):
    folder = tmp_path / "ordner"
    folder.mkdir()
    make_pdf(TEXT, name="ordner/bericht.pdf")
    options = OutputOptions(folder, ("deutsch",))

    process_files(find_pdf_files(folder), weak_words, options)

    assert len(list(folder.iterdir())) == 3
    assert [path.name for path in find_pdf_files(folder)] == ["bericht.pdf"]


def test_unexpected_error_keeps_old_results_and_leaves_no_partial_file(
    tmp_path, make_pdf, weak_words, monkeypatch, caplog
):
    pdf = make_pdf(TEXT, name="bericht.pdf")
    output_dir = tmp_path / "output"
    options = OutputOptions(output_dir, ("deutsch",))
    process_files([pdf], weak_words, options)
    old_summary = options.summary_pdf(pdf).read_bytes()

    def broken_summary(*args, **kwargs):
        Path(args[3]).write_bytes(b"halb geschrieben")
        raise OSError("Datenträger voll")

    monkeypatch.setattr(processing, "save_summary_as_pdf", broken_summary)

    assert process_files([pdf], weak_words, options) == (0, 1)
    assert "Fehler beim Verarbeiten der Datei bericht.pdf" in caplog.text
    assert "Datenträger voll" in caplog.text
    assert options.summary_pdf(pdf).read_bytes() == old_summary
    assert sorted(path.suffix for path in output_dir.iterdir()) == [".pdf", ".pdf"]


def test_marking_forbidden_writes_only_summary(tmp_path, make_pdf, weak_words):
    source = make_pdf(TEXT, name="offen.pdf")
    protected = tmp_path / "geschuetzt.pdf"
    with pikepdf.open(source) as pdf:
        pdf.save(
            protected,
            encryption=pikepdf.Encryption(
                owner="o", user="", allow=pikepdf.Permissions(modify_annotation=False)
            ),
        )
    output_dir = tmp_path / "output"

    assert process_files([protected], weak_words, OutputOptions(output_dir, ("deutsch",))) == (
        1,
        0,
    )
    assert [path.name for path in output_dir.iterdir()] == [
        "geschuetzt_weak_words_findings_deutsch.pdf"
    ]
