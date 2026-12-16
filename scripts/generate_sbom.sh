#!/usr/bin/env bash
# Erzeugt die SBOM (CycloneDX 1.7, JSON) für die Laufzeit-Abhängigkeiten.
#
# Die Abhängigkeiten aus requirements.txt werden in eine frische virtuelle
# Umgebung installiert, damit die SBOM genau die ausgelieferten Pakete samt
# transitiver Abhängigkeiten und Lizenzen enthält - ohne Entwicklungswerkzeuge.
#
# Voraussetzung: pip install -r requirements-dev.txt
set -euo pipefail

cd "$(dirname "$0")/.."
venv="$(mktemp -d)"
trap 'rm -rf "$venv"' EXIT

python3 -m venv --without-pip "$venv"
python3 -m pip --quiet --python "$venv/bin/python" install -r requirements.txt

cyclonedx-py environment \
    --spec-version 1.7 \
    --output-format JSON \
    --output-reproducible \
    --pyproject pyproject.toml \
    --mc-type application \
    --validate \
    --output-file sbom/weakwords.cdx.json \
    "$venv/bin/python"
