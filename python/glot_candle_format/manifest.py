# SPDX-License-Identifier: Apache-2.0
"""Manifest validation and datasetHash (spec §4)."""
import hashlib
import json
from pathlib import Path

SCHEMA_PATH = Path(__file__).resolve().parents[2] / "schema" / "manifest.schema.json"


def validate_manifest(manifest: dict) -> list[str]:
    """Returns schema errors as `path: message` lines; empty when valid."""
    import jsonschema

    schema = json.loads(SCHEMA_PATH.read_text(encoding="utf-8"))
    validator = jsonschema.Draft202012Validator(schema)
    return [f"/{'/'.join(map(str, e.path))}: {e.message}" for e in validator.iter_errors(manifest)]


def _check_no_floats(value) -> None:
    if isinstance(value, float):
        raise ValueError("canonical_json: floats are not used in manifests; use integers or strings")
    if isinstance(value, dict):
        for v in value.values():
            _check_no_floats(v)
    elif isinstance(value, list):
        for v in value:
            _check_no_floats(v)


def canonical_json(value) -> bytes:
    """RFC 8785 (JCS) canonical JSON for the value types a manifest uses.

    Keys sorted, no whitespace, UTF-8. Manifests hold only strings, integers, booleans,
    arrays and objects, where JCS equals sorted-key compact JSON for ASCII keys.
    """
    _check_no_floats(value)
    return json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode()


def dataset_hash(files: list[dict], symbols: list[dict]) -> str:
    """SHA-256 of the canonical JSON of `{"files": ..., "symbols": ...}` from the manifest: the
    stored rows and everything that decides how they are read, such as `priceScale`."""
    body = canonical_json({"files": files, "symbols": symbols})
    return "sha256:" + hashlib.sha256(body).hexdigest()
