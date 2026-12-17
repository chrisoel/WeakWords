"""Prüft die Projektdateien: Version und Abhängigkeiten haben je eine Quelle."""

import re
import tomllib
from pathlib import Path

import pytest
from packaging.requirements import Requirement

import weakwords

ROOT = Path(__file__).resolve().parent.parent
PYPROJECT = tomllib.loads((ROOT / "pyproject.toml").read_text(encoding="utf-8"))


def pinned(file_name):
    """Die mit ``==`` gepinnten Pakete einer requirements-Datei (ohne ``-r``)."""
    text = (ROOT / file_name).read_text(encoding="utf-8")
    pins = re.findall(r"^([A-Za-z0-9_.-]+)==(\S+)$", text, flags=re.MULTILINE)
    return {Requirement(name).name.lower(): version for name, version in pins}


def test_version_comes_from_pyproject():
    assert weakwords.__version__ == PYPROJECT["project"]["version"]


@pytest.mark.parametrize(
    ("pyproject", "expected"),
    [
        ('[project]\nname = "weakwords"\nversion = "7.1"\n', "7.1"),
        ('[project]\nname = "anderes-projekt"\nversion = "1.0"\n', "9.9"),
        (None, "9.9"),
    ],
)
def test_version_outside_source_tree_comes_from_metadata(
    monkeypatch, tmp_path, pyproject, expected
):
    package = tmp_path / "weakwords"
    package.mkdir()
    if pyproject is not None:
        (tmp_path / "pyproject.toml").write_text(pyproject, encoding="utf-8")
    monkeypatch.setattr(weakwords, "__file__", str(package / "__init__.py"))
    monkeypatch.setattr(weakwords.metadata, "version", lambda name: {"weakwords": "9.9"}[name])

    assert weakwords._read_version() == expected


@pytest.mark.parametrize(
    ("declared", "file_name"),
    [
        (PYPROJECT["project"]["dependencies"], "requirements.txt"),
        (PYPROJECT["project"]["optional-dependencies"]["dev"], "requirements-dev.txt"),
    ],
)
def test_requirements_pin_exactly_the_declared_dependencies(declared, file_name):
    """pyproject.toml nennt die erlaubten Versionen, requirements*.txt die getesteten."""
    pins = pinned(file_name)
    requirements = [Requirement(entry) for entry in declared]

    assert sorted(pins) == sorted(requirement.name.lower() for requirement in requirements)
    for requirement in requirements:
        version = pins[requirement.name.lower()]
        assert requirement.specifier.contains(version), f"{requirement} erlaubt {version} nicht"
