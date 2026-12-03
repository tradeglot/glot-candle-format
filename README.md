# Glot Candle Format

An open format for storing and exchanging market bars and ticks: Parquet files in a fixed folder layout plus a `manifest.json` that names the symbols, the data license and a hash of every file. Glot uses it for sample datasets, user imports (CSV, MetaTrader 5 history export) and recorded feeds, and a backtest names the exact data it used through the dataset hash.

> **Status: draft 0.1, in development.** Glot is not released yet. The layout and columns may change until 1.0 is frozen.

## Design in brief

- **Exact prices:** prices are stored as scaled integers (`price = value × 10^-priceScale`), so every platform reads the same values; no floats, no rounding.
- **Predictable paths:** `FX/XAUUSD/M15/2024.parquet` comes straight from the canonical symbol `TG:FX:XAUUSD`, the timeframe and the year. Bars are stored per calendar year, ticks per month, all in UTC.
- **Verifiable:** the manifest records SHA-256, row count and first and last time of every file; `datasetHash` is the SHA-256 of the canonical JSON (RFC 8785) of the file list.
- **Licensed:** `license` is required. The format is open; the data is only as free as its source allows.

## What is in this repository

| Path | Content | License |
| --- | --- | --- |
| [`spec/glot-candle-format-1.0.md`](spec/glot-candle-format-1.0.md) | The specification | CC BY 4.0 |
| [`schema/manifest.schema.json`](schema/manifest.schema.json) | JSON Schema for `manifest.json` | Apache 2.0 |
| [`examples/synthetic-gold/`](examples/synthetic-gold/) | A complete dataset with synthetic prices (not market data) | CC0-1.0 data, Apache 2.0 manifest |
| [`python/`](python/) | Reference reader and writer (`glot_candle_format`): paths, scaled prices, Parquet bars, CSV import, manifest and dataset checks | Apache 2.0 |

## Use the Python library

```bash
python3 -m pip install "pyarrow>=19" "jsonschema>=4.23"
cd python
python3 -m glot_candle_format build --csv bars.csv --out my-dataset --dataset my-gold \
  --symbol TG:FX:XAUUSD --timeframe M15 --price-scale 2 --tick-size 0.01 --currency USD \
  --license LicenseRef-user-import
python3 -m glot_candle_format check my-dataset
```

The CSV has a header row (`time,open,high,low,close,volume`, optional `tick_count`, `spread_close`, `spread_avg`, `spread_max`), prices as decimal strings without thousands separators (`4116.40`) and times in ISO 8601 UTC or Unix milliseconds. Readers in Rust and TypeScript are planned.

## Develop

```bash
python3 -m pip install "pyarrow>=19" "jsonschema>=4.23" "pytest>=8"
just check
```

Contributions need a signed [CLA](CLA.md); see [CONTRIBUTING.md](CONTRIBUTING.md). Names and logos: [TRADEMARKS.md](TRADEMARKS.md).
