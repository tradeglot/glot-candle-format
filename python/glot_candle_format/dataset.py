# SPDX-License-Identifier: Apache-2.0
"""Build and check whole datasets (spec §1, §4)."""
import hashlib
import json
from datetime import datetime, timezone
from pathlib import Path

from .bars import NS_PER_MS, check_bars, read_bars, write_bars
from .manifest import dataset_hash, validate_manifest
from .paths import bar_file_path, symbol_path, tick_file_path
from .ticks import check_ticks, read_ticks, tick_ns, write_ticks

FORMAT = "glot-candle-format/1.0"


def _sha256(path: Path) -> str:
    return "sha256:" + hashlib.sha256(path.read_bytes()).hexdigest()


def _utc(ms: int) -> datetime:
    return datetime.fromtimestamp(ms / 1000, tz=timezone.utc)


def _entry(out: Path, rel: str, symbol: str, kind: str, first: int, last: int, rows: int) -> dict:
    return {"path": rel, "symbol": symbol, "kind": kind, "sha256": _sha256(out / rel),
            "rows": rows, "from": first, "to": last}


def _write_manifest(out: Path, dataset: str, version: str, license: str, source: str, symbol: dict,
                    files: list[dict]) -> dict:
    manifest = {"format": FORMAT, "dataset": dataset, "version": version, "license": license,
                "source": source, "symbols": [symbol], "files": files,
                "datasetHash": dataset_hash(files, [symbol])}
    errors = validate_manifest(manifest)
    if errors:
        raise ValueError("manifest does not validate: " + "; ".join(errors))
    (out / "manifest.json").write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
    return manifest


def build_dataset(out: Path, dataset: str, symbol: dict, timeframe: str, rows: list[dict],
                  license: str, source: str, version: str = "1") -> dict:
    """Writes yearly bar files for one symbol and its manifest.json; returns the manifest.
    `symbol` is a manifest symbol entry (symbol, priceBasis, volumeKind, priceScale, ...)."""
    by_year: dict[int, list[dict]] = {}
    for r in sorted(rows, key=lambda r: r["time"]):
        by_year.setdefault(_utc(r["time"]).year, []).append(r)
    files = []
    for year, part in sorted(by_year.items()):
        rel = bar_file_path(symbol["symbol"], timeframe, year)
        write_bars(out / rel, part, symbol["priceScale"])
        entry = _entry(out, rel, symbol["symbol"], "bars", part[0]["time"], part[-1]["time"], len(part))
        files.append({**entry, "timeframe": timeframe})
    return _write_manifest(out, dataset, version, license, source, symbol, files)


def build_tick_dataset(out: Path, dataset: str, symbol: dict, rows: list[dict], license: str,
                       source: str, version: str = "1") -> dict:
    """Writes monthly tick files for one symbol and its manifest.json; returns the manifest.
    Rows are `write_ticks` rows; ticks with equal times keep their order."""
    by_month: dict[tuple[int, int], list[dict]] = {}
    for r in sorted(rows, key=tick_ns):
        day = _utc(tick_ns(r) // NS_PER_MS)
        by_month.setdefault((day.year, day.month), []).append(r)
    files = []
    for (year, month), part in sorted(by_month.items()):
        rel = tick_file_path(symbol["symbol"], year, month)
        write_ticks(out / rel, part, symbol["priceScale"], symbol["priceBasis"])
        first, last = (tick_ns(part[i]) // NS_PER_MS for i in (0, -1))
        files.append(_entry(out, rel, symbol["symbol"], "ticks", first, last, len(part)))
    return _write_manifest(out, dataset, version, license, source, symbol, files)


def _check_file(root: Path, f: dict, symbol: dict) -> list[str]:
    """Problems of one listed file: place, hash, rows, order and time range."""
    path, name = root / f["path"], f["path"]
    if not path.exists():
        return [f"{name}: missing"]
    problems = [] if _sha256(path) == f["sha256"] else [f"{name}: sha256 differs"]
    try:
        if f["kind"] == "bars":
            rows = read_bars(path, symbol["priceScale"])
            check_bars(rows)
            stem = "%Y"
            folder = f["timeframe"]
        else:
            rows = read_ticks(path, symbol["priceScale"])
            check_ticks(rows, symbol["priceBasis"])
            stem = "%Y-%m"
            folder = "ticks"
    except (ValueError, KeyError, OSError) as e:
        return problems + [f"{name}: {e}"]
    if len(rows) != f["rows"]:
        return problems + [f"{name}: {len(rows)} rows, manifest says {f['rows']}"]
    if not rows:
        return problems
    first, last = rows[0]["time"], rows[-1]["time"]
    if (first, last) != (f["from"], f["to"]):
        problems.append(f"{name}: time range differs from the manifest")
    for edge in {_utc(first).strftime(stem), _utc(last).strftime(stem)}:
        if name != f"{symbol_path(f['symbol'])}/{folder}/{edge}.parquet":
            problems.append(f"{name}: holds rows that belong in another file")
            break
    return problems


def check_dataset(root: Path) -> list[str]:
    """Checks a dataset folder: manifest schema, datasetHash, and each file's place, hash, rows,
    order and time range."""
    manifest = json.loads((root / "manifest.json").read_text(encoding="utf-8"))
    problems = validate_manifest(manifest)
    if problems:
        return problems
    if manifest["datasetHash"] != dataset_hash(manifest["files"], manifest["symbols"]):
        problems.append("datasetHash does not match files and symbols")
    symbols = {s["symbol"]: s for s in manifest["symbols"]}
    for f in manifest["files"]:
        if f["symbol"] not in symbols:
            problems.append(f"{f['path']}: symbol {f['symbol']} not in symbols")
            continue
        problems += _check_file(root, f, symbols[f["symbol"]])
    return problems
