"""Baut die Programmdatei der Oberfläche mit PyInstaller.

Ergebnis in dist/: WeakWords.exe (Windows), WeakWords.app (macOS) bzw.
WeakWords (Linux). Voraussetzung im selben Python:

    pip install -r requirements.txt pyinstaller

pyproject.toml wird mitgeliefert, damit die Programmdatei ihre Version kennt.
"""

import os
import sys
from pathlib import Path

import PyInstaller.__main__

ROOT = Path(__file__).resolve().parent.parent


def main() -> None:
    PyInstaller.__main__.run(
        [
            str(ROOT / "packaging" / "weakwords_gui.py"),
            "--name=WeakWords",
            f"--paths={ROOT}",  # Paket direkt aus dem Quellcode
            "--windowed",  # kein Konsolenfenster
            # macOS: .app-Bundle statt einer Datei, sonst startet sie sehr langsam.
            "--onedir" if sys.platform == "darwin" else "--onefile",
            # Wortliste und pyproject.toml (für die Version) mitliefern
            f"--add-data={ROOT / 'weakwords' / 'weak_words.yaml'}{os.pathsep}weakwords",
            "--collect-all=pypdfium2_raw",  # PDFium-Bibliothek
            f"--add-data={ROOT / 'pyproject.toml'}{os.pathsep}.",
            "--noconfirm",
            "--clean",
            f"--distpath={ROOT / 'dist'}",
            f"--workpath={ROOT / 'build'}",
            f"--specpath={ROOT / 'build'}",
        ]
    )


if __name__ == "__main__":
    main()
