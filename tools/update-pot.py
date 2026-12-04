#!/usr/bin/env python3
"""Regenerate the gettext template, including runtime-generated DTC strings."""

import csv
import json
import subprocess
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
POT = ROOT / "po" / "obd2-viewer.pot"
DTC_CATALOG = ROOT / "src" / "obd2_viewer" / "data" / "dtc-codes.csv"
SOURCES = sorted((ROOT / "src" / "obd2_viewer").glob("*.py"))

with tempfile.TemporaryDirectory(prefix="obd2-viewer-pot-") as temp_dir:
    template = Path(temp_dir) / "ui.pot"
    subprocess.run(
        [
            "xgettext", "--from-code=UTF-8", "--language=Python",
            "--keyword=_", f"--output={template}",
            *(str(source.relative_to(ROOT)) for source in SOURCES),
        ],
        cwd=ROOT,
        check=True,
    )
    pot_text = template.read_text(encoding="utf-8").rstrip() + "\n\n"

with DTC_CATALOG.open(encoding="utf-8", newline="") as catalog_file:
    for row in csv.DictReader(catalog_file):
        code = row.get("code", "").strip()
        description = row.get("en", "").strip()
        if not code or not description:
            continue
        pot_text += (
            f"msgctxt {json.dumps(f'DTC: {code}', ensure_ascii=False)}\n"
            f"msgid {json.dumps(description, ensure_ascii=False)}\n"
            'msgstr ""\n\n'
        )

POT.write_text(pot_text.rstrip() + "\n", encoding="utf-8")
