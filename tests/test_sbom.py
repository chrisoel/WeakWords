"""Prüft, dass die SBOM zu Projektversion und gepinnten Abhängigkeiten passt."""

import json
import re
from pathlib import Path

import weakwords

ROOT = Path(__file__).resolve().parent.parent


def load_sbom():
    return json.loads((ROOT / "sbom" / "weakwords.cdx.json").read_text(encoding="utf-8"))


def canonical(name):
    return re.sub(r"[-_.]+", "-", name).lower()


def test_sbom_is_cyclonedx_1_7():
    sbom = load_sbom()
    assert sbom["bomFormat"] == "CycloneDX"
    assert sbom["specVersion"] == "1.7"


def test_sbom_describes_current_project_version():
    component = load_sbom()["metadata"]["component"]
    pyproject = (ROOT / "pyproject.toml").read_text(encoding="utf-8")
    assert component["name"] == "weakwords"
    assert component["version"] == weakwords.__version__
    assert f'\nversion = "{weakwords.__version__}"\n' in pyproject


def test_sbom_contains_pinned_requirements():
    requirements = (ROOT / "requirements.txt").read_text(encoding="utf-8")
    pinned = dict(re.findall(r"^([A-Za-z0-9_.-]+)==(\S+)$", requirements, flags=re.MULTILINE))
    components = {canonical(c["name"]): c["version"] for c in load_sbom()["components"]}

    assert pinned
    for name, version in pinned.items():
        assert components.get(canonical(name)) == version, f"SBOM ist veraltet für {name}"
