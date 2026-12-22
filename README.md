<!-- tradeglot:header -->
<div align="center">

# Glot Candle Format

**An open, verifiable format for market bars and ticks: Parquet files, exact prices and a hashed manifest.**

[![Status](https://img.shields.io/badge/version-1.0-0b1f3a)](#status)
[![License](https://img.shields.io/badge/license-Apache%202.0%20%7C%20CC%20BY%204.0-blue)](LICENSE)
[![Part of TradeGlot](https://img.shields.io/badge/part%20of-TradeGlot-0b1f3a)](https://github.com/tradeglot)

[Language spec](https://github.com/tradeglot/glot-spec) · [All repositories](https://github.com/tradeglot) · [tradeglot.com](https://tradeglot.com)

</div>
<!-- /tradeglot:header -->

An open format for storing and exchanging market bars and ticks: Parquet files in a fixed folder layout plus a `manifest.json` that names the symbols, the data license and a hash of every file. It is made for sample datasets, user imports (CSV, MetaTrader 5 history export) and recorded feeds, and a dataset hash that names the exact data.

<a id="status"></a>

> **Version 1.0, stable.** The layout, columns and manifest are fixed; 1.x only adds optional columns and fields ([versions](spec/glot-candle-format-1.0.md#7-versions)). The Python library here reads and writes the format. Glot Studio is in beta and imports CSV today; reading these datasets in the engine is planned. Changes: [CHANGELOG.md](CHANGELOG.md).

## Design in brief

- **Exact prices:** prices are stored as scaled integers (`price = value × 10^-priceScale`), so every platform reads the same values; no floats, no rounding.
- **Predictable paths:** `FX/XAUUSD/M15/2024.parquet` comes straight from the canonical symbol `TG:FX:XAUUSD`, the timeframe and the year. Bars are stored per calendar year, ticks per month, all in UTC.
- **Verifiable:** the manifest records SHA-256, row count and first and last time of every file; `datasetHash` is the SHA-256 of the canonical JSON (RFC 8785) of the file list and the symbol entries.
- **Licensed:** `license` is required. The format is open; the data is only as free as its source allows.

## What is in this repository

| Path | Content | License |
| --- | --- | --- |
| [`spec/glot-candle-format-1.0.md`](spec/glot-candle-format-1.0.md) | The specification | CC BY 4.0 |
| [`schema/manifest.schema.json`](schema/manifest.schema.json) | JSON Schema for `manifest.json` | Apache 2.0 |
| [`examples/synthetic-gold/`](examples/synthetic-gold/) | A complete dataset with synthetic prices (not market data) | CC0-1.0 data, Apache 2.0 manifest |
| [`python/`](python/) | Reference reader and writer (`glot_candle_format`): paths, scaled prices, Parquet bars and ticks, CSV import, manifest and dataset checks | Apache 2.0 |

## Use the Python library

```bash
python3 -m pip install "pyarrow>=19" "jsonschema>=4.23"
cd python
python3 -m glot_candle_format build --csv bars.csv --out my-dataset --dataset my-gold \
  --symbol TG:FX:XAUUSD --timeframe M15 --price-scale 2 --tick-size 0.01 --currency USD \
  --license LicenseRef-user-import
python3 -m glot_candle_format check my-dataset
```

The CSV has a header row (`time,open,high,low,close,volume`, optional `tick_count`, `spread_close`, `spread_avg`, `spread_max`), prices as decimal strings without thousands separators (`4116.40`) and times in ISO 8601 UTC or Unix milliseconds. For ticks, replace `--timeframe M15` with `--ticks`; the columns are `time`, `bid`, `ask` and optional `last` and `volume`. Readers in Rust and TypeScript are planned.

## Develop

```bash
python3 -m pip install "pyarrow>=19" "jsonschema>=4.23" "pytest>=8"
just check
```

Contributions need a signed [CLA](CLA.md); see [CONTRIBUTING.md](CONTRIBUTING.md). Names and logos: [TRADEMARKS.md](TRADEMARKS.md).

<!-- tradeglot:footer -->
## Part of the Glot language project

Glot is the trading language of [TradeGlot](https://tradeglot.com), the platform that connects traders' accounts, code and AI tools in one place. Glot brings Pine Script and MQL ideas into one deterministic, AI-friendly language; try it in [Glot Studio (Beta)](https://studio-preview.tradeglot.com/). Each repository states its own version and status.

<details>
<summary>All open repositories</summary>

| Area | Repository | What it is |
| --- | --- | --- |
| Language and standards | [glot-spec](https://github.com/tradeglot/glot-spec) | The language specification and grammar |
|  | [tgs](https://github.com/tradeglot/tgs) | TradeGlot Standards and conformance suites |
| Formats and protocols | [glot-engine-protocol](https://github.com/tradeglot/glot-engine-protocol) | Front end to engine protocol and TypeScript client |
|  | [glot-report-schema](https://github.com/tradeglot/glot-report-schema) | Backtest report format and validator |
|  | **glot-candle-format** (this repository) | Market data format and Python library |
| Building blocks | [glot-charts](https://github.com/tradeglot/glot-charts) | Financial chart library for the web |
|  | [glot-extension-api](https://github.com/tradeglot/glot-extension-api) | API for Glot Studio extensions |
|  | [glot-extension-samples](https://github.com/tradeglot/glot-extension-samples) | Sample extensions |
|  | [glot-studio](https://github.com/tradeglot/glot-studio) | Open web IDE for Glot |
|  | [glot-sdk](https://github.com/tradeglot/glot-sdk) | TypeScript, Python and Go SDKs |
| AI and learning | [glot-mcp](https://github.com/tradeglot/glot-mcp) | MCP server interface for AI assistants |
|  | [mcp-hub](https://github.com/tradeglot/mcp-hub) | Hosted TradeGlot MCP server: setup and tools |
|  | [glot-skills](https://github.com/tradeglot/glot-skills) | Agent Skills for writing Glot |
|  | [glot-examples](https://github.com/tradeglot/glot-examples) | Sample indicators and strategies |
|  | [vscode-glot](https://github.com/tradeglot/vscode-glot) | VS Code extension |

</details>
<!-- /tradeglot:footer -->
