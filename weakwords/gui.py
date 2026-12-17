"""Grafische Oberfläche für Anwender ohne Kommandozeile.

Start: ``weakwords-gui``, ``python -m weakwords.gui`` oder die Programmdatei
aus dem GitHub-Release. Die Analyse läuft in einem eigenen Thread, damit das
Fenster bedienbar bleibt; Fortschritt und Protokoll kommen über eine
Warteschlange zurück in den Thread der Oberfläche.
"""

import logging
import os
import queue
import subprocess
import sys
import threading
import tkinter as tk
from collections.abc import Callable
from functools import partial
from pathlib import Path
from tkinter import filedialog, messagebox, scrolledtext, ttk
from typing import cast

from weakwords import __version__
from weakwords.config import DEFAULT_LANGUAGES, LOG_FORMAT, WEAK_WORDS_FILE, logger
from weakwords.pdf_processor import DEFAULT_LIMITS, InputLimits
from weakwords.processing import OutputOptions, find_pdf_files, process_files
from weakwords.summary_generator import REPORT_LANGUAGES
from weakwords.weak_words_loader import load_weak_words, read_languages

AUTOMATIC = "automatisch"
OUTPUT_SUBFOLDER = "weak_words_ergebnisse"
POLL_MILLISECONDS = 100


class _QueueHandler(logging.Handler):
    """Leitet Protokollmeldungen aus dem Arbeits-Thread an die Oberfläche weiter."""

    def __init__(self, events: "queue.Queue[tuple[str, object]]") -> None:
        super().__init__(logging.INFO)
        self.events = events
        self.setFormatter(logging.Formatter(LOG_FORMAT, "%H:%M:%S"))

    def emit(self, record: logging.LogRecord) -> None:
        self.events.put(("log", self.format(record)))


def open_folder(path: Path) -> None:
    """Öffnet einen Ordner im Dateimanager des Betriebssystems."""
    if sys.platform == "win32":
        os.startfile(path.resolve())
    else:
        command = "open" if sys.platform == "darwin" else "xdg-open"
        # Absoluter Pfad: beginnt nie mit "-" und wird daher nie als Option gelesen.
        subprocess.run([command, str(path.resolve())], check=False)


def _ignore_event(command: Callable[[], None], _event: object) -> None:
    command()


def _rank(language: str) -> int:
    return DEFAULT_LANGUAGES.index(language) if language in DEFAULT_LANGUAGES else 0


class WeakWordsApp:
    """Hauptfenster: PDFs wählen, Optionen setzen, Analyse starten."""

    def __init__(self, root: tk.Tk, weak_words_file: Path = WEAK_WORDS_FILE) -> None:
        self.root = root
        self.files: list[Path] = []
        self.events: queue.Queue[tuple[str, object]] = queue.Queue()
        self.worker: threading.Thread | None = None
        self.handler = _QueueHandler(self.events)
        self.previous_level = logger.level
        logger.addHandler(self.handler)
        logger.setLevel(logging.INFO)

        root.title(f"Weak-Words Analysis Tool {__version__}")
        root.minsize(640, 520)
        root.protocol("WM_DELETE_WINDOW", self.close)

        self.weak_words_file = tk.StringVar(value=str(weak_words_file))
        self.output_folder = tk.StringVar()
        self.report_language = tk.StringVar(value=AUTOMATIC)
        self.apply_marking = tk.BooleanVar(value=True)
        self.max_pages = tk.StringVar(value=str(DEFAULT_LIMITS.max_pages))
        self.max_megabytes = tk.StringVar(value=str(DEFAULT_LIMITS.max_megabytes))
        self.status = tk.StringVar(
            value="PDF-Dateien hinzufügen (Strg+O, Ordner: Strg+Umschalt+O) und "
            "Analyse starten (Strg+Enter)."
        )
        self.language_vars: dict[str, tk.BooleanVar] = {}

        self._build()
        self._bind_shortcuts()
        self._load_languages()
        self.root.after(POLL_MILLISECONDS, self.poll)

    # -- Aufbau ------------------------------------------------------------

    def _build(self) -> None:
        frame = ttk.Frame(self.root, padding=12)
        frame.pack(fill=tk.BOTH, expand=True)
        frame.columnconfigure(0, pad=12)
        frame.columnconfigure(1, weight=1)
        frame.rowconfigure(0, weight=1)
        frame.rowconfigure(8, weight=1)

        ttk.Label(frame, text="PDF-Dateien").grid(row=0, column=0, sticky="nw", pady=4)
        self.file_list = tk.Listbox(frame, height=6)
        self.file_list.grid(row=0, column=1, sticky="nsew", pady=4)
        buttons = ttk.Frame(frame)
        buttons.grid(row=0, column=2, sticky="n", padx=(8, 0), pady=4)
        ttk.Button(buttons, text="Dateien …", command=self.choose_files).pack(fill=tk.X)
        ttk.Button(buttons, text="Ordner …", command=self.choose_folder).pack(fill=tk.X, pady=4)
        ttk.Button(buttons, text="Leeren", command=self.clear_files).pack(fill=tk.X)

        ttk.Label(frame, text="Ausgabeordner").grid(row=1, column=0, sticky="w", pady=4)
        ttk.Entry(frame, textvariable=self.output_folder).grid(row=1, column=1, sticky="ew", pady=4)
        ttk.Button(frame, text="Wählen …", command=self.choose_output_folder).grid(
            row=1, column=2, sticky="ew", padx=(8, 0), pady=4
        )

        ttk.Label(frame, text="Weak-Words-Liste").grid(row=2, column=0, sticky="w", pady=4)
        ttk.Entry(frame, textvariable=self.weak_words_file).grid(
            row=2, column=1, sticky="ew", pady=4
        )
        ttk.Button(frame, text="Wählen …", command=self.choose_weak_words_file).grid(
            row=2, column=2, sticky="ew", padx=(8, 0), pady=4
        )

        ttk.Label(frame, text="Sprachen").grid(row=3, column=0, sticky="w", pady=4)
        self.language_frame = ttk.Frame(frame)
        self.language_frame.grid(row=3, column=1, columnspan=2, sticky="w", pady=4)

        ttk.Label(frame, text="Bericht").grid(row=4, column=0, sticky="w", pady=4)
        options = ttk.Frame(frame)
        options.grid(row=4, column=1, columnspan=2, sticky="w", pady=4)
        ttk.Combobox(
            options,
            textvariable=self.report_language,
            values=(AUTOMATIC, *REPORT_LANGUAGES),
            state="readonly",
            width=12,
        ).pack(side=tk.LEFT)
        ttk.Checkbutton(
            options, text="Fundstellen im PDF markieren", variable=self.apply_marking
        ).pack(side=tk.LEFT, padx=(16, 0))

        ttk.Label(frame, text="Höchstens").grid(row=5, column=0, sticky="w", pady=4)
        limits = ttk.Frame(frame)
        limits.grid(row=5, column=1, columnspan=2, sticky="w", pady=4)
        for variable, unit in ((self.max_pages, "Seiten"), (self.max_megabytes, "MB je PDF")):
            ttk.Spinbox(
                limits, textvariable=variable, from_=0, to=100_000, increment=100, width=8
            ).pack(side=tk.LEFT)
            ttk.Label(limits, text=unit).pack(side=tk.LEFT, padx=(4, 16))
        ttk.Label(limits, text="(0 = unbegrenzt)").pack(side=tk.LEFT)

        actions = ttk.Frame(frame)
        actions.grid(row=6, column=0, columnspan=3, sticky="ew", pady=(12, 4))
        self.start_button = ttk.Button(actions, text="Analyse starten", command=self.start)
        self.start_button.pack(side=tk.LEFT)
        self.open_button = ttk.Button(
            actions, text="Ausgabeordner öffnen", command=self.open_output, state=tk.DISABLED
        )
        self.open_button.pack(side=tk.LEFT, padx=8)
        self.progress = ttk.Progressbar(actions, mode="determinate")
        self.progress.pack(side=tk.LEFT, fill=tk.X, expand=True)

        ttk.Label(frame, textvariable=self.status).grid(
            row=7, column=0, columnspan=3, sticky="w", pady=4
        )
        self.log = scrolledtext.ScrolledText(frame, height=8, state=tk.DISABLED, wrap=tk.WORD)
        self.log.grid(row=8, column=0, columnspan=3, sticky="nsew")

    def _bind_shortcuts(self) -> None:
        """Tastenkürzel für die häufigsten Schritte; Tab wechselt zwischen den Feldern."""
        shortcuts: dict[str, Callable[[], None]] = {
            "<Control-o>": self.choose_files,
            "<Control-O>": self.choose_folder,  # Strg+Umschalt+O
            "<Control-Return>": self.start,
        }
        for sequence, command in shortcuts.items():
            self.root.bind(sequence, partial(_ignore_event, command))

    def _load_languages(self) -> None:
        """Zeigt die Sprachen der gewählten Weak-Words-Liste zur Auswahl an."""
        for child in self.language_frame.winfo_children():
            child.destroy()
        previous = {name for name, var in self.language_vars.items() if var.get()}
        self.language_vars = {}
        try:
            languages = read_languages(self.weak_words_file.get())
        except (OSError, ValueError) as error:
            self.status.set(f"Die Weak-Words-Liste ist nicht lesbar: {error}")
            return
        selected = previous & set(languages) or set(DEFAULT_LANGUAGES) & set(languages)
        # Gleiche Reihenfolge wie auf der Kommandozeile: sie entscheidet, zu welcher
        # Sprache Schreibweisen gehören, die in mehreren Sprachen vorkommen.
        languages.sort(key=lambda name: (name not in DEFAULT_LANGUAGES, _rank(name)))
        for language in languages:
            var = tk.BooleanVar(value=language in selected)
            ttk.Checkbutton(self.language_frame, text=language, variable=var).pack(
                side=tk.LEFT, padx=(0, 12)
            )
            self.language_vars[language] = var

    # -- Auswahl -----------------------------------------------------------

    def add_files(self, paths: list[Path]) -> None:
        for path in paths:
            if path not in self.files:
                self.files.append(path)
                self.file_list.insert(tk.END, str(path))
        if self.files and not self.output_folder.get():
            self.output_folder.set(str(self.files[0].parent / OUTPUT_SUBFOLDER))

    def choose_files(self) -> None:
        names = filedialog.askopenfilenames(
            parent=self.root, title="PDF-Dateien wählen", filetypes=[("PDF", "*.pdf *.PDF")]
        )
        self.add_files([Path(name) for name in names])

    def choose_folder(self) -> None:
        folder = filedialog.askdirectory(parent=self.root, title="Ordner mit PDF-Dateien")
        if folder:
            self.add_files(find_pdf_files(Path(folder)))

    def clear_files(self) -> None:
        self.files.clear()
        self.file_list.delete(0, tk.END)

    def choose_output_folder(self) -> None:
        folder = filedialog.askdirectory(parent=self.root, title="Ausgabeordner wählen")
        if folder:
            self.output_folder.set(folder)

    def choose_weak_words_file(self) -> None:
        name = filedialog.askopenfilename(
            parent=self.root, title="Weak-Words-Liste wählen", filetypes=[("YAML", "*.yaml *.yml")]
        )
        if name:
            self.weak_words_file.set(name)
            self._load_languages()

    # -- Analyse -----------------------------------------------------------

    def _options(self) -> OutputOptions | None:
        """Prüft die Eingaben; zeigt bei Fehlern einen Hinweis und gibt None zurück."""
        languages = tuple(name for name, var in self.language_vars.items() if var.get())
        problem = None
        if not self.files:
            problem = "Bitte mindestens eine PDF-Datei hinzufügen."
        elif not self.output_folder.get().strip():
            problem = "Bitte einen Ausgabeordner wählen."
        elif not languages:
            problem = "Bitte mindestens eine Sprache auswählen."
        elif not all(var.get().strip().isdigit() for var in (self.max_pages, self.max_megabytes)):
            problem = "Seiten und MB bitte als ganze Zahl ab 0 angeben (0 = unbegrenzt)."
        if problem:
            messagebox.showwarning("Eingaben unvollständig", problem, parent=self.root)
            return None
        report_language = self.report_language.get()
        return OutputOptions(
            output_folder=Path(self.output_folder.get().strip()),
            languages=languages,
            apply_marking=self.apply_marking.get(),
            report_language=None if report_language == AUTOMATIC else report_language,
            limits=InputLimits(int(self.max_pages.get()), int(self.max_megabytes.get())),
        )

    def start(self) -> None:
        options = self._options()
        if options is None:
            return
        self.start_button.state(["disabled"])
        self.open_button.state(["disabled"])
        self.progress.configure(maximum=len(self.files), value=0)
        self.status.set("Analyse läuft …")
        self.worker = threading.Thread(
            target=self._run,
            args=(list(self.files), Path(self.weak_words_file.get()), options),
            daemon=True,  # Schließen des Fensters beendet das Programm sofort
        )
        self.worker.start()

    def _run(self, files: list[Path], weak_words_file: Path, options: OutputOptions) -> None:
        """Läuft im Arbeits-Thread; meldet alles über ``self.events``."""
        try:
            weak_words = load_weak_words(weak_words_file, options.languages)
        except (OSError, ValueError) as error:
            logger.error("Die Weak-Words konnten nicht geladen werden: %s", error)
            self.events.put(("error", str(error)))
            return
        result = process_files(
            files,
            weak_words,
            options,
            lambda done, total, path, ok: self.events.put(("progress", done)),
        )
        self.events.put(("done", result))

    def poll(self) -> None:
        """Verarbeitet die Meldungen des Arbeits-Threads im Thread der Oberfläche."""
        while True:
            try:
                kind, value = self.events.get_nowait()
            except queue.Empty:
                break
            self._handle(kind, value)
        self.root.after(POLL_MILLISECONDS, self.poll)

    def _handle(self, kind: str, value: object) -> None:
        if kind == "log":
            self.log.configure(state=tk.NORMAL)
            self.log.insert(tk.END, f"{value}\n")
            self.log.see(tk.END)
            self.log.configure(state=tk.DISABLED)
        elif kind == "progress":
            self.progress.configure(value=cast(int, value))
        elif kind == "error":
            self._finish(f"Abgebrochen: {value}")
            messagebox.showerror("Weak-Words-Liste nicht lesbar", str(value), parent=self.root)
        else:  # "done"
            processed, failed = cast(tuple[int, int], value)
            self._finish(f"Fertig: {processed} Datei(en) verarbeitet, {failed} fehlgeschlagen.")
            self.open_button.state(["!disabled"])

    def _finish(self, message: str) -> None:
        self.status.set(message)
        self.start_button.state(["!disabled"])
        self.worker = None

    @property
    def running(self) -> bool:
        return self.worker is not None

    def open_output(self) -> None:
        open_folder(Path(self.output_folder.get()))

    def close(self) -> None:
        logger.removeHandler(self.handler)
        logger.setLevel(self.previous_level)
        self.root.destroy()


def main() -> None:
    root = tk.Tk()
    WeakWordsApp(root)
    root.mainloop()


if __name__ == "__main__":
    main()
