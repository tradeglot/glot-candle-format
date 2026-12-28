# SPDX-License-Identifier: Apache-2.0
"""Command line: build a dataset from CSV bars or ticks, or check a dataset folder.

  python -m glot_candle_format build --csv BARS.csv --out DIR --dataset ID --symbol TG:FX:XAUUSD \
      --timeframe M15 --price-scale 2 --tick-size 0.01 --currency USD --license LicenseRef-user-import
  python -m glot_candle_format build --ticks ...   (CSV ticks; no --timeframe)
  python -m glot_candle_format build --input-format binance --csv BTCUSDT-1h-2026-11.csv ... \
      --symbol TG:CR:BTCUSDT --timeframe H1 --price-scale 2 --tick-size 0.01 --currency USDT \
      --price-basis last --volume-kind real   (Binance public kline files)
  python -m glot_candle_format check DIR
"""
import argparse
import sys
from pathlib import Path

from .csv_io import read_binance_klines, read_csv_bars, read_csv_ticks
from .dataset import build_dataset, build_tick_dataset, check_dataset


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(prog="glot_candle_format")
    sub = ap.add_subparsers(dest="cmd", required=True)
    b = sub.add_parser("build")
    for flag in ("csv", "out", "dataset", "symbol", "tick-size", "currency", "license"):
        b.add_argument(f"--{flag}", required=True)
    kind = b.add_mutually_exclusive_group(required=True)
    kind.add_argument("--timeframe", help="the CSV holds bars of this timeframe")
    kind.add_argument("--ticks", action="store_true", help="the CSV holds ticks")
    b.add_argument("--price-scale", type=int, required=True)
    b.add_argument("--price-basis", default="bid", choices=["bid", "last"])
    b.add_argument("--volume-kind", default="tick", choices=["tick", "real"])
    b.add_argument("--time-zone", default="UTC")
    b.add_argument("--source", default="CSV import")
    b.add_argument("--input-format", default="gcf", choices=["gcf", "binance"],
                   help="gcf: CSV with the spec's column names; binance: Binance kline CSV")
    c = sub.add_parser("check")
    c.add_argument("dir")
    a = ap.parse_args(argv)
    if a.cmd == "check":
        problems = check_dataset(Path(a.dir))
        for p in problems:
            print(p)
        print(f"check: {len(problems)} problems")
        return 1 if problems else 0
    symbol = {"symbol": a.symbol, "priceBasis": a.price_basis, "volumeKind": a.volume_kind,
              "priceScale": a.price_scale, "tickSize": a.tick_size, "currency": a.currency,
              "timeZone": a.time_zone}
    text, out = Path(a.csv).read_text(encoding="utf-8"), Path(a.out)
    if a.ticks:
        rows, unit = read_csv_ticks(text), "ticks"
        m = build_tick_dataset(out, a.dataset, symbol, rows, a.license, a.source)
    else:
        reader = read_binance_klines if a.input_format == "binance" else read_csv_bars
        rows, unit = reader(text), "bars"
        m = build_dataset(out, a.dataset, symbol, a.timeframe, rows, a.license, a.source)
    print(f"wrote {sum(f['rows'] for f in m['files'])} {unit} in {len(m['files'])} files, {m['datasetHash']}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
