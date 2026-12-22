# SPDX-License-Identifier: Apache-2.0
import json
from decimal import Decimal

import pytest

from glot_candle_format import (build_dataset, build_tick_dataset, check_dataset, read_ticks,
                                validate_manifest, write_ticks)
from glot_candle_format.__main__ import main
from glot_candle_format.csv_io import read_csv_ticks

GOLD = {"symbol": "TG:FX:XAUUSD", "priceBasis": "bid", "volumeKind": "tick", "priceScale": 2,
        "tickSize": "0.01", "currency": "USD", "timeZone": "UTC"}
CSV = """time,bid,ask,last,volume
2025-01-31T23:59:59Z,2797.10,2797.35,,
2025-02-01T00:00:00Z,2797.12,2797.36,2797.20,1.5
2025-02-01T00:00:00Z,2797.11,2797.36,,2
"""


def test_ticks_round_trip_in_file_order(tmp_path):
    path = tmp_path / "t.parquet"
    assert write_ticks(path, read_csv_ticks(CSV), 2) == 3
    back = read_ticks(path, 2)
    assert [r["bid"] for r in back] == [Decimal("2797.10"), Decimal("2797.12"), Decimal("2797.11")]
    assert "last" not in back[0] and back[1]["last"] == Decimal("2797.20")
    assert back[1]["time"] == back[2]["time"] == 1738368000000
    assert [r.get("volume") for r in back] == [None, 1.5, 2.0]


def test_nanosecond_times_are_kept_and_truncated_to_milliseconds(tmp_path):
    row = {"time_ns": 1738368000000123456, "last": "1.25"}
    write_ticks(tmp_path / "t.parquet", [row], 2, "last")
    back = read_ticks(tmp_path / "t.parquet", 2)[0]
    assert (back["time_ns"], back["time"]) == (1738368000000123456, 1738368000000)


@pytest.mark.parametrize("row, basis, message", [
    ({"time": 0, "bid": "2.00", "ask": "3.00"}, "bid", "is before"),
    ({"time": 9, "bid": "2.00"}, "bid", "needs ask"),
    ({"time": 9, "bid": "2.00", "ask": "1.99"}, "bid", "below bid"),
    ({"time": 9, "bid": "2.00", "ask": "3.00"}, "last", "needs last"),
])
def test_write_refuses_bad_ticks(tmp_path, row, basis, message):
    first = {"time": 5, "bid": "1.00", "ask": "1.01", "last": "1.00"}
    with pytest.raises(ValueError, match=message):
        write_ticks(tmp_path / "t.parquet", [first, row], 2, basis)


def test_tick_dataset_splits_by_month_and_checks_clean(tmp_path):
    m = build_tick_dataset(tmp_path, "demo", GOLD, read_csv_ticks(CSV), "LicenseRef-user-import", "t")
    assert [f["path"] for f in m["files"]] == ["FX/XAUUSD/ticks/2025-01.parquet",
                                               "FX/XAUUSD/ticks/2025-02.parquet"]
    assert [f["rows"] for f in m["files"]] == [1, 2]
    assert check_dataset(tmp_path) == []


def test_check_finds_rows_in_the_wrong_file(tmp_path):
    from glot_candle_format import dataset_hash
    m = build_tick_dataset(tmp_path, "demo", GOLD, read_csv_ticks(CSV), "LicenseRef-user-import", "t")
    wrong = "FX/XAUUSD/ticks/2025-03.parquet"
    (tmp_path / m["files"][1]["path"]).rename(tmp_path / wrong)
    m["files"][1]["path"] = wrong
    m["datasetHash"] = dataset_hash(m["files"], m["symbols"])
    (tmp_path / "manifest.json").write_text(json.dumps(m))
    assert check_dataset(tmp_path) == [f"{wrong}: holds rows that belong in another file"]


def test_daily_bars_of_another_zone_go_by_their_utc_time(tmp_path):
    # The first trading day of 2025 in UTC+2 opens at 22:00 UTC on December 31.
    bar = {"time": 1735682400000, "open": "1.00", "high": "1.00", "low": "1.00", "close": "1.00", "volume": 1}
    symbol = dict(GOLD, timeZone="Europe/Athens")
    m = build_dataset(tmp_path, "d", symbol, "D1", [bar], "LicenseRef-user-import", "t")
    assert m["files"][0]["path"] == "FX/XAUUSD/D1/2024.parquet"
    assert check_dataset(tmp_path) == []


@pytest.mark.parametrize("change", [
    {"path": "FX/../../secret/M15/2025.parquet"},
    {"path": "FX/XAUUSD/S30/2025.parquet", "timeframe": "S30"},
    {"path": "FX/XAUUSD/M0/2025.parquet"},
    {"timeframe": None},
    {"kind": "ticks"},
])
def test_manifest_refuses_bad_file_entries(tmp_path, change):
    bar = {"time": 0, "open": "1.00", "high": "1.00", "low": "1.00", "close": "1.00", "volume": 1}
    m = build_dataset(tmp_path, "d", GOLD, "M15", [bar], "LicenseRef-user-import", "t")
    assert validate_manifest(m) == []
    entry = {**m["files"][0], **change}
    m["files"] = [{k: v for k, v in entry.items() if v is not None}]
    assert validate_manifest(m) != []


def test_command_line_builds_ticks(tmp_path, capsys):
    (tmp_path / "t.csv").write_text(CSV)
    out = str(tmp_path / "ds")
    args = ["build", "--csv", str(tmp_path / "t.csv"), "--out", out, "--dataset", "demo", "--ticks",
            "--symbol", "TG:FX:XAUUSD", "--price-scale", "2", "--tick-size", "0.01",
            "--currency", "USD", "--license", "LicenseRef-user-import"]
    assert main(args) == 0
    assert main(["check", out]) == 0
    assert "wrote 3 ticks in 2 files" in capsys.readouterr().out
