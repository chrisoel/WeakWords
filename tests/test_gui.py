"""Tests der Oberfläche.

Sie brauchen tkinter und eine Anzeige; ohne Bildschirm (Server, CI) laufen sie
mit ``xvfb-run -a pytest``.
"""

import contextlib
import logging
import runpy
import sys
import time
from functools import partial

import pytest
from pdf_helpers import read_text

tk = pytest.importorskip("tkinter")

from weakwords import gui  # noqa: E402 - erst nach der Prüfung auf tkinter
from weakwords.config import logger  # noqa: E402
from weakwords.pdf_processor import DEFAULT_LIMITS, InputLimits  # noqa: E402
from weakwords.processing import OutputOptions  # noqa: E402

TEXT = "This often works. Das ist oft einfach zu bedienen."
WORDS = """
deutsch:
  Menge:
    Oft: "Wie oft genau?"
francais:
  Quantite:
    Souvent: "Combien de fois ?"
english:
  Quantity:
    Often: "How often?"
"""


@pytest.fixture
def root():
    try:
        window = tk.Tk()
    except tk.TclError as error:  # pragma: no cover - nur ohne Anzeige
        pytest.skip(f"Keine Anzeige verfügbar: {error}")
    window.withdraw()
    yield window
    with contextlib.suppress(tk.TclError):  # schon durch close() geschlossen
        window.destroy()


@pytest.fixture
def words_file(tmp_path):
    path = tmp_path / "words.yaml"
    path.write_text(WORDS, encoding="utf-8")
    return path


@pytest.fixture
def app(root, words_file):
    application = gui.WeakWordsApp(root, words_file)
    yield application
    logger.removeHandler(application.handler)
    logger.setLevel(application.previous_level)


@pytest.fixture
def dialogs(monkeypatch):
    """Ersetzt alle Dialoge; Antworten werden über ``answers`` vorgegeben."""
    answers = {}
    shown = []
    monkeypatch.setattr(gui.filedialog, "askopenfilenames", lambda **_: answers["files"])
    monkeypatch.setattr(gui.filedialog, "askopenfilename", lambda **_: answers["file"])
    monkeypatch.setattr(gui.filedialog, "askdirectory", lambda **_: answers["folder"])
    for name in ("showwarning", "showerror"):
        monkeypatch.setattr(
            gui.messagebox, name, lambda title, text, name=name, **_: shown.append((name, text))
        )
    return answers, shown


@pytest.fixture
def pdfs(tmp_path, make_pdf):
    folder = tmp_path / "input"
    folder.mkdir()
    return [make_pdf(TEXT, name=f"input/{name}.pdf") for name in ("a", "b")]


def wait(app, timeout=30):
    deadline = time.monotonic() + timeout
    while app.running:
        assert time.monotonic() < deadline, "Die Analyse ist nicht fertig geworden."
        app.root.update()
        time.sleep(0.01)
    app.poll()  # restliche Meldungen


def selected_languages(app):
    return [name for name, var in app.language_vars.items() if var.get()]


def test_languages_in_command_line_order_and_defaults(app):
    assert list(app.language_vars) == ["english", "deutsch", "francais"]
    assert selected_languages(app) == ["english", "deutsch"]
    names = [child["text"] for child in app.language_frame.winfo_children()]
    assert names == ["English", "German", "French"]


def test_display_name():
    assert gui.display_name("deutsch") == "German"
    assert gui.display_name("espanol") == "Espanol"


@pytest.mark.parametrize("with_documents", [True, False])
def test_default_output_folder(monkeypatch, tmp_path, with_documents):
    monkeypatch.setattr(gui.Path, "home", lambda: tmp_path)
    if with_documents:
        (tmp_path / "Documents").mkdir()
        expected = tmp_path / "Documents" / "WeakWords"
    else:
        expected = tmp_path / "WeakWords"
    assert gui.default_output_folder() == expected
    assert not expected.exists()  # wird erst bei der Analyse angelegt


def test_window_starts_with_default_output_folder(app):
    assert app.output_folder.get() == str(gui.default_output_folder())


def test_other_word_list_keeps_selection(app, dialogs, tmp_path):
    answers, _ = dialogs
    app.language_vars["english"].set(False)
    app.language_vars["francais"].set(True)
    other = tmp_path / "other.yaml"
    other.write_text("deutsch: {}\nfrancais: {}\n", encoding="utf-8")

    answers["file"] = ""
    app.choose_weak_words_file()
    assert list(app.language_vars) == ["english", "deutsch", "francais"]

    answers["file"] = str(other)
    app.choose_weak_words_file()
    assert app.weak_words_file.get() == str(other)
    assert list(app.language_vars) == ["deutsch", "francais"]
    assert selected_languages(app) == ["deutsch", "francais"]


def test_unreadable_word_list_is_reported(root, tmp_path):
    application = gui.WeakWordsApp(root, tmp_path / "fehlt.yaml")
    assert application.language_vars == {}
    assert "cannot be read" in application.status.get()
    application.close()


def test_choose_files_folder_and_output(app, dialogs, pdfs, tmp_path):
    answers, _ = dialogs
    answers["files"] = [str(pdfs[1])]
    app.choose_files()
    assert app.files == [pdfs[1]]
    default = app.output_folder.get()

    answers["folder"] = ""
    app.choose_folder()
    answers["folder"] = str(pdfs[0].parent)
    app.choose_folder()
    assert app.files == [pdfs[1], pdfs[0]]
    assert app.file_list.get(0, tk.END) == (str(pdfs[1]), str(pdfs[0]))

    answers["folder"] = ""
    app.choose_output_folder()
    assert app.output_folder.get() == default
    answers["folder"] = str(tmp_path / "ziel")
    app.choose_output_folder()
    assert app.output_folder.get() == str(tmp_path / "ziel")

    app.clear_files()
    assert app.files == []
    assert app.file_list.size() == 0


@pytest.mark.parametrize(
    ("prepare", "message"),
    [
        (lambda app, pdfs: None, "at least one PDF file"),
        (lambda app, pdfs: (app.add_files(pdfs), app.output_folder.set(" ")), "output folder"),
        (
            lambda app, pdfs: (
                app.add_files(pdfs),
                [var.set(False) for var in app.language_vars.values()],
            ),
            "at least one language",
        ),
    ],
)
def test_start_checks_inputs(app, dialogs, pdfs, prepare, message):
    _, shown = dialogs
    prepare(app, pdfs)
    app.start()
    assert not app.running
    assert len(shown) == 1
    assert shown[0][0] == "showwarning"
    assert message in shown[0][1]


def test_analysis_runs_in_background(app, dialogs, pdfs, tmp_path):
    _, shown = dialogs
    app.add_files(pdfs)
    app.output_folder.set(str(tmp_path / "output"))

    app.start()
    assert app.running
    assert "disabled" in app.start_button.state()
    wait(app)

    assert shown == []
    assert app.status.get() == "Done: 2 file(s) processed, 0 failed."
    assert app.progress["value"] == 2
    assert "disabled" not in app.start_button.state()
    assert "disabled" not in app.open_button.state()
    assert "Verarbeite Datei: b.pdf" in app.log.get("1.0", tk.END)
    summary = read_text(tmp_path / "output" / "a_weak_words_findings_english_deutsch.pdf")[0]
    assert "Gefundene Weak-Words insgesamt: 2" in summary


def test_report_language_and_without_marking(app, pdfs, tmp_path):
    app.add_files(pdfs[:1])
    app.output_folder.set(str(tmp_path / "output"))
    app.language_vars["deutsch"].set(False)
    app.report_language.set("English")
    app.apply_marking.set(False)
    assert app.report_choices == {"automatic": None, "German": "deutsch", "English": "english"}

    app.start()
    wait(app)

    assert [path.name for path in (tmp_path / "output").iterdir()] == [
        "a_weak_words_findings_english.pdf"
    ]
    summary = read_text(tmp_path / "output" / "a_weak_words_findings_english.pdf")[0]
    assert "Weak words found in total: 1" in summary


def test_broken_word_list_stops_analysis(app, dialogs, pdfs, words_file, tmp_path):
    _, shown = dialogs
    app.add_files(pdfs)
    app.output_folder.set(str(tmp_path / "output"))
    words_file.write_text("english: [kaputt", encoding="utf-8")

    app.start()
    wait(app)

    assert app.status.get().startswith("Cancelled: Die Datei")
    assert shown[0][0] == "showerror"
    assert "kein gültiges YAML" in shown[0][1]
    assert "disabled" in app.open_button.state()
    assert not (tmp_path / "output").exists()


def test_open_output_uses_file_manager(app, monkeypatch, tmp_path):
    opened = []
    monkeypatch.setattr(gui, "open_folder", opened.append)
    app.output_folder.set(str(tmp_path))
    app.open_output()
    assert opened == [tmp_path]


@pytest.mark.parametrize(
    ("platform", "expected"),
    [("win32", ("startfile",)), ("darwin", ("run", "open")), ("linux", ("run", "xdg-open"))],
)
def test_open_folder_per_platform(monkeypatch, tmp_path, platform, expected):
    calls = []
    monkeypatch.setattr(gui.sys, "platform", platform)
    monkeypatch.setattr(
        gui.os, "startfile", lambda path: calls.append(("startfile",)), raising=False
    )
    monkeypatch.setattr(
        gui.subprocess, "run", lambda command, check: calls.append(("run", command[0]))
    )
    gui.open_folder(tmp_path)
    assert calls == [expected]


def test_close_restores_logging(root, words_file):
    level = logger.level
    application = gui.WeakWordsApp(root, words_file)
    assert application.handler in logger.handlers
    assert logger.level == logging.INFO

    application.close()

    assert application.handler not in logger.handlers
    assert logger.level == level
    with pytest.raises(tk.TclError):
        root.winfo_exists()


@pytest.mark.filterwarnings("ignore::RuntimeWarning")  # Modul ist schon importiert
def test_module_entry_point_opens_and_closes_window(monkeypatch):
    windows = []

    def mainloop(window):
        windows.append(window.title())
        window.tk.call(window.protocol("WM_DELETE_WINDOW"))  # wie Klick auf "Schließen"

    monkeypatch.setattr(tk.Tk, "mainloop", mainloop)
    handlers = list(logger.handlers)

    runpy.run_module("weakwords.gui", run_name="__main__")

    assert windows == [f"Weak-Words Analysis Tool {gui.__version__}"]
    assert logger.handlers == handlers
    assert "weakwords.gui" in sys.modules


def test_gui_uses_fixed_default_limits(app, pdfs):
    app.add_files(pdfs)
    options = app._options()
    assert options is not None
    assert options.limits == DEFAULT_LIMITS


def test_limits_skip_large_files(app, pdfs, make_pdf, monkeypatch, tmp_path):
    monkeypatch.setattr(gui, "OutputOptions", partial(OutputOptions, limits=InputLimits(1, 0)))
    large = make_pdf(TEXT, TEXT, name="input/gross.pdf")
    app.add_files([large, *pdfs])
    app.output_folder.set(str(tmp_path / "output"))

    app.start()
    wait(app)

    assert app.status.get() == "Done: 2 file(s) processed, 1 failed."
    assert "Datei gross.pdf übersprungen" in app.log.get("1.0", tk.END)


def test_keyboard_shortcuts(app, monkeypatch):
    calls = []
    for name in ("choose_files", "choose_folder", "start"):
        monkeypatch.setattr(app, name, lambda name=name: calls.append(name))
    app._bind_shortcuts()  # mit den ersetzten Methoden neu binden
    app.root.deiconify()
    app.root.focus_force()
    app.root.update()

    for sequence in ("<Control-o>", "<Control-O>", "<Control-Return>"):
        app.root.event_generate(sequence, when="tail")
    app.root.update()

    assert calls == ["choose_files", "choose_folder", "start"]
    assert "Ctrl+O" in app.status.get()
