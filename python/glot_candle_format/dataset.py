# SPDX-License-Identifier: Apache-2.0
"""Build and check whole datasets (spec §1, §4)."""
import hashlib
import json
from datetime import datetime, timezone
from pathlib import Path

import pyarrow.parquet as pq

from .bars import read_bars, write_bars
from .manifest import dataset_hash, validate_manifest
from .paths import bar_file_path

FORMAT = "glot-candle-format/1.0"


def _sha256(path: Path) -> str:
    return "sha256:" + hashlib.sha256(path.read_bytes()).hexdigest()


def _year(ms: int) -> int:
    return datetime.fromtimestamp(ms / 1000, tz=timezone.utc).year


def build_dataset(out: Path, dataset: str, symbol: dict, timeframe: str, rows: list[dict],
                  license: str, source: str, version: str = "1") -> dict:
    """Writes yearly bar files for one symbol and its manifest.json; returns the manifest.
    `symbol` is a manifest symbol entry (symbol, priceBasis, volumeKind, priceScale, ...)."""
    by_year: dict[int, list[dict]] = {}
    for r in sorted(rows, key=lambda r: r["time"]):
        by_year.setdefault(_year(r["time"]), []).append(r)
    files = []
    for year, part in sorted(by_year.items()):
        rel = bar_file_path(symbol["symbol"], timeframe, year)
        write_bars(out / rel, part, symbol["priceScale"])
        files.append({"path": rel, "symbol": symbol["symbol"], "kind": "bars", "timeframe": timeframe,
                      "sha256": _sha256(out / rel), "rows": len(part),
                      "from": part[0]["time"], "to": part[-1]["time"]})
    manifest = {"format": FORMAT, "dataset": dataset, "version": version, "license": license,
                "source": source, "symbols": [symbol], "files": files,
                "datasetHash": dataset_hash(files)}
    errors = validate_manifest(manifest)
    if errors:
        raise ValueError("manifest does not validate: " + "; ".join(errors))
    (out / "manifest.json").write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
    return manifest


def check_dataset(root: Path) -> list[str]:
    """Checks a dataset folder: manifest schema, datasetHash, and each file's hash, rows and range."""
    manifest = json.loads((root / "manifest.json").read_text(encoding="utf-8"))
    problems = validate_manifest(manifest)
    if problems:
        return problems
    if manifest["datasetHash"] != dataset_hash(manifest["files"]):
        problems.append("datasetHash does not match the files array")
    scales = {s["symbol"]: s["priceScale"] for s in manifest["symbols"]}
    for f in manifest["files"]:
        path = root / f["path"]
        if not path.exists():
            problems.append(f"{f['path']}: missing")
            continue
        if _sha256(path) != f["sha256"]:
            problems.append(f"{f['path']}: sha256 differs")
        if f["kind"] == "bars":
            if f["symbol"] not in scales:
                problems.append(f"{f['path']}: symbol {f['symbol']} not in symbols")
                continue
            bars = read_bars(path, scales[f["symbol"]])
            if len(bars) != f["rows"]:
                problems.append(f"{f['path']}: {len(bars)} rows, manifest says {f['rows']}")
            elif bars and (bars[0]["time"] != f["from"] or bars[-1]["time"] != f["to"]):
                problems.append(f"{f['path']}: time range differs from the manifest")
        elif pq.read_metadata(path).num_rows != f["rows"]:
            problems.append(f"{f['path']}: row count differs from the manifest")
    return problems
