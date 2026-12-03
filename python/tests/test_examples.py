# SPDX-License-Identifier: Apache-2.0
import json
from pathlib import Path

from glot_candle_format import check_dataset, validate_manifest

EXAMPLE = Path(__file__).resolve().parents[2] / "examples" / "synthetic-gold"


def test_example_dataset_checks_clean():
    assert check_dataset(EXAMPLE) == []


def test_manifest_without_license_is_refused():
    manifest = json.loads((EXAMPLE / "manifest.json").read_text())
    del manifest["license"]
    assert any("license" in e for e in validate_manifest(manifest))
