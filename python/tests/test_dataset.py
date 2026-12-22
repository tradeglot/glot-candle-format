# SPDX-License-Identifier: Apache-2.0
import json
from decimal import Decimal

import pytest

from glot_candle_format import build_dataset, check_dataset, dataset_hash, read_bars, write_bars
from glot_candle_format.__main__ import main
from glot_candle_format.csv_io import read_csv_bars

GOLD = {"symbol": "TG:FX:XAUUSD", "priceBasis": "bid", "volumeKind": "tick", "priceScale": 2,
        "tickSize": "0.01", "contractSize": "100", "currency": "USD", "timeZone": "UTC"}
CSV = """time,open,high,low,close,volume,spread_close
2024-12-31T23:45:00Z,2624.10,2625.00,2623.80,2624.55,812,25
2025-01-02T00:00:00Z,2624.60,2626.20,2624.10,2625.90,1043,22
1735776900000,2625.90,2627.35,2625.40,2627.00,977,24
"""


def test_write_and_read_bars_round_trip(tmp_path):
    rows = read_csv_bars(CSV)
    write_bars(tmp_path / "b.parquet", rows, 2)
    back = read_bars(tmp_path / "b.parquet", 2)
    assert [r["time"] for r in back] == [r["time"] for r in rows]
    assert back[1]["close"] == Decimal("2625.90")
    assert back[0]["spread_close"] == 25


def test_write_refuses_unsorted_or_duplicate_times(tmp_path):
    rows = read_csv_bars(CSV)
    with pytest.raises(ValueError, match="not after"):
        write_bars(tmp_path / "b.parquet", [rows[1], rows[0]], 2)
    with pytest.raises(ValueError, match="not after"):
        write_bars(tmp_path / "b.parquet", [rows[0], rows[0]], 2)


def test_write_refuses_impossible_ohlc(tmp_path):
    row = dict(read_csv_bars(CSV)[0], high="2600.00")
    with pytest.raises(ValueError, match="high/low"):
        write_bars(tmp_path / "b.parquet", [row], 2)


def test_build_splits_by_year_and_checks_clean(tmp_path):
    m = build_dataset(tmp_path, "demo-gold", GOLD, "M15", read_csv_bars(CSV),
                      "LicenseRef-user-import", "test")
    assert [f["path"] for f in m["files"]] == ["FX/XAUUSD/M15/2024.parquet", "FX/XAUUSD/M15/2025.parquet"]
    assert [f["rows"] for f in m["files"]] == [1, 2]
    assert m["datasetHash"] == dataset_hash(m["files"], [GOLD])
    assert check_dataset(tmp_path) == []


def test_check_finds_a_changed_file(tmp_path):
    build_dataset(tmp_path, "demo-gold", GOLD, "M15", read_csv_bars(CSV), "LicenseRef-user-import", "t")
    manifest = json.loads((tmp_path / "manifest.json").read_text())
    manifest["files"][0]["rows"] = 5
    (tmp_path / "manifest.json").write_text(json.dumps(manifest))
    problems = check_dataset(tmp_path)
    assert "datasetHash does not match files and symbols" in problems
    assert any("1 rows, manifest says 5" in p for p in problems)


def test_dataset_hash_ignores_key_order_and_refuses_floats():
    a = [{"path": "x", "rows": 1}]
    b = [{"rows": 1, "path": "x"}]
    assert dataset_hash(a, [GOLD]) == dataset_hash(b, [dict(reversed(GOLD.items()))])
    with pytest.raises(ValueError):
        dataset_hash([{"rows": 1.5}], [GOLD])


def test_dataset_hash_covers_how_prices_are_read():
    files = [{"path": "x", "rows": 1}]
    assert dataset_hash(files, [GOLD]) != dataset_hash(files, [dict(GOLD, priceScale=3)])


def test_dataset_hash_vector():
    """A fixed value other implementations can check against (spec §4)."""
    files = [{"path": "FX/XAUUSD/M15/2025.parquet", "symbol": "TG:FX:XAUUSD", "kind": "bars",
              "timeframe": "M15", "sha256": "sha256:" + "0" * 64, "rows": 1, "from": 0, "to": 0}]
    assert dataset_hash(files, [GOLD]) == "sha256:6fb9388e919629a80c53ed634ccadd01aa9659c24c66929bdc3f18da7dcadcf6"


def test_command_line_build_and_check(tmp_path, capsys):
    (tmp_path / "bars.csv").write_text(CSV)
    out = tmp_path / "ds"
    args = ["build", "--csv", str(tmp_path / "bars.csv"), "--out", str(out), "--dataset", "demo",
            "--symbol", "TG:FX:XAUUSD", "--timeframe", "M15", "--price-scale", "2",
            "--tick-size", "0.01", "--currency", "USD", "--license", "LicenseRef-user-import"]
    assert main(args) == 0
    assert main(["check", str(out)]) == 0
    assert "check: 0 problems" in capsys.readouterr().out
