# SPDX-License-Identifier: Apache-2.0
"""Binance kline CSV import. The rows below are made up; they only follow Binance's column layout."""
from glot_candle_format.__main__ import main
from glot_candle_format.csv_io import read_binance_klines

MS = ("1764547200000,64250.01000000,64400.00000000,64100.50000000,64300.25000000,12.50000000,"
      "1764550799999,803000.00000000,1520,6.10000000,392000.00000000,0\n"
      "1764550800000,64300.25000000,64500.00000000,64280.00000000,64480.00000000,9.25000000,"
      "1764554399999,595000.00000000,1210,5.00000000,322000.00000000,0\n")
HEADER = ("open_time,open,high,low,close,volume,close_time,quote_volume,count,"
          "taker_buy_volume,taker_buy_quote_volume,ignore\n")


def test_reads_millisecond_rows():
    rows = read_binance_klines(MS)
    assert [r["time"] for r in rows] == [1764547200000, 1764550800000]
    assert rows[0]["open"] == "64250.01000000" and rows[0]["tick_count"] == 1520
    assert rows[1]["volume"] == 9.25


def test_header_and_microseconds():
    micro = MS.replace("1764547200000,", "1764547200000000,", 1)
    rows = read_binance_klines(HEADER + micro)
    assert len(rows) == 2 and rows[0]["time"] == 1764547200000


def test_build_command(tmp_path):
    src = tmp_path / "BTCUSDT-1h.csv"
    src.write_text(MS, encoding="utf-8")
    out = tmp_path / "ds"
    code = main(["build", "--input-format", "binance", "--csv", str(src), "--out", str(out),
                 "--dataset", "test-binance", "--symbol", "TG:CR:BTCUSDT", "--timeframe", "H1",
                 "--price-scale", "2", "--tick-size", "0.01", "--currency", "USDT",
                 "--license", "LicenseRef-user-import", "--price-basis", "last",
                 "--volume-kind", "real"])
    assert code == 0
    assert main(["check", str(out)]) == 0
