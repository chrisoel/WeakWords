"""Weak-Words Analysis Tool: findet und markiert vage Formulierungen in PDF-Dokumenten."""

import tomllib
from importlib import metadata
from pathlib import Path


def _read_version() -> str:
    """Liest die Version aus der einzigen Quelle: ``pyproject.toml``.

    Im Quellcode-Verzeichnis wird die Datei direkt gelesen, damit eine
    Versionsänderung ohne Neuinstallation gilt; installiert (auch als
    Programmdatei) stammt die Version aus den Paket-Metadaten.
    """
    pyproject = Path(__file__).resolve().parent.parent / "pyproject.toml"
    if pyproject.is_file():
        project = tomllib.loads(pyproject.read_text(encoding="utf-8")).get("project", {})
        if project.get("name") == "weakwords":
            return str(project["version"])
    return metadata.version("weakwords")


__version__ = _read_version()
