# Glot Candle Format 1.0 (draft 0.1)

Status: draft for review · 2026-12-03 · Open standard (TradeGlot Standard TGS-8; text CC BY 4.0, tools Apache 2.0) · Schema: [manifest.schema.json](../schema/manifest.schema.json) · Example: [synthetic-gold/](../examples/synthetic-gold/) · Reference library: [python/](../python/)

> **Draft.** Glot is in development. The layout and columns may change until 1.0 is frozen.

Glot Candle Format (GCF) is how bars and ticks are stored and exchanged: bundled sample datasets, user imports (CSV, MetaTrader 5 history export), recordings of public market feeds, and later data stores. Planned readers: Rust, TypeScript (browser, through Parquet in WebAssembly) and Python (reference library in this repository).

## 1. Dataset layout

A dataset is a folder (or a ZIP of that folder, extension `.gcf.zip`):

```
<dataset>/
├── manifest.json
└── <class>/<symbol-path>/<timeframe>/<year>.parquet     (bars)
    <class>/<symbol-path>/ticks/<year>-<month>.parquet   (ticks)
```

- `<class>` is the asset class from the canonical symbol: `FX`, `CR`, `EQ`, `IX`, `CM`, `FU`, `BD`.
- `<symbol-path>` is the rest of the canonical symbol with `:` replaced by `/`: `TG:FX:XAUUSD` → `FX/XAUUSD/`; `TG:EQ:US:AAPL` → `EQ/US/AAPL/`.
- `<timeframe>` uses the Glot names (`M1`, `M15`, `H1`, `D1`, ...). Only `M1` and above are stored; higher timeframes may be stored or derived by the reader.
- Files hold one calendar year (bars) or one month (ticks) in UTC, rows sorted by time, no duplicate times.

## 2. Bar columns

| Column | Parquet type | Required | Meaning |
| --- | --- | --- | --- |
| `time` | INT64, TIMESTAMP(NANOS, UTC) | Yes | Bar **open** time (as `time` in the language) |
| `open`, `high`, `low`, `close` | INT64 | Yes | Price in units of `10^-priceScale` (see manifest) |
| `volume` | DOUBLE | Yes | Unitless; tick or real per `volumeKind` |
| `tick_count` | INT32 | No | Number of ticks in the bar |
| `spread_close` | INT64 | No | Spread at bar close, same price units |
| `spread_avg` | INT64 | No | Average spread in the bar |
| `spread_max` | INT64 | No | Largest spread in the bar |

Prices are stored as scaled integers so readers on every platform get the same exact values (the `price` type is fixed-point, [spec](https://github.com/tradeglot/glot-spec/blob/main/spec/glot-spec-0.3.md) §4.4). A reader converts with `price = value × 10^-priceScale`.

Bar times must be whole milliseconds, because the VM's `time` is in milliseconds ([`data-and-trading.md`](https://github.com/tradeglot/glot-spec/blob/main/spec/stdlib/data-and-trading.md) §1.1). Intraday bars anchor at 00:00 UTC; `D1`, `W1` and `MN1` anchor to the manifest `timeZone`.

## 3. Tick columns

| Column | Parquet type | Required | Meaning |
| --- | --- | --- | --- |
| `time` | INT64, TIMESTAMP(NANOS, UTC) | Yes | Tick time; the VM truncates to milliseconds and keeps file order for equal times |
| `bid`, `ask` | INT64 | Yes for `bid` basis | Scaled prices |
| `last` | INT64 | Yes for `last` basis | Scaled last traded price |
| `volume` | DOUBLE | No | Unitless |

## 4. Manifest

`manifest.json` validates against [manifest.schema.json](../schema/manifest.schema.json). It holds: format version (`glot-candle-format/1.0`), dataset id and version, data license and source, one entry per symbol (canonical symbol, `priceBasis` `bid` or `last`, `volumeKind`, `priceScale`, `tickSize`, `contractSize`, `currency`, `session` string in the Glot session syntax, `timeZone`, `adjustment`), and one entry per file (path, SHA-256, row count, first and last time).

`datasetHash` is the SHA-256 of the RFC 8785 canonical JSON of the `files` array. It goes into the run contract of the Glot Engine Protocol (§8), so a backtest names the exact data it used.

## 5. Licenses

`license` is required. The tools and the standard are open; the data is only as free as its source allows. Bundled sample datasets use licenses that allow redistribution; user-imported data is marked `LicenseRef-user-import` and is never uploaded by Glot Studio. Recordings of exchange feeds carry the exchange's terms.

## 6. CSV interchange

For import and export, a CSV with a header row uses the same column names. Prices in CSV are decimal strings in international format without thousands separators (`4116.40`), times are ISO 8601 UTC (`2026-01-02T00:00:00Z`) or Unix milliseconds. MT5 history export columns (`<DATE> <TIME> <OPEN> ...`) are mapped by the importer (Engine Protocol `data/import`) and the user confirms the time zone of the source.

## 7. Open questions for review

- Integer scaled prices instead of Parquet DECIMAL or DOUBLE.
- Folder path built from the canonical symbol with `:` → `/`.
- Yearly bar files and monthly tick files.
- `datasetHash` over the canonical `files` array.
