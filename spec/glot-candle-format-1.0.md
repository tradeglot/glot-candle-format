# Glot Candle Format 1.0

Status: **1.0, stable** · 2026-12 · Open standard (TradeGlot Standard TGS-8; text CC BY 4.0, tools Apache 2.0) · Schema: [manifest.schema.json](../schema/manifest.schema.json) · Example: [synthetic-gold/](../examples/synthetic-gold/) · Reference library: [python/](../python/) · Changes: [CHANGELOG.md](../CHANGELOG.md)

The layout, columns and manifest fields in this document are fixed (§7).

Glot Candle Format (GCF) is how bars and ticks are stored and exchanged: bundled sample datasets, user imports (CSV, MetaTrader 5 history export), recordings of public market feeds, and later data stores. The Python reference library in this repository reads and writes it. Readers in Rust and TypeScript are planned; until then the Glot engine imports bars as CSV (§6).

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
- `<timeframe>` uses the Glot names (`M1`, `M15`, `H1`, `D1`, `W1`, `MN1`, ...). Only `M1` and above are stored; higher timeframes may be stored or derived by the reader.
- Files hold one calendar year (bars) or one month (ticks) in UTC, decided by the `time` of the row, also for bars that anchor to another zone. Rows are sorted by time. Bar times are unique; ticks may share a time (§3).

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

Prices are stored as scaled integers so readers on every platform get the same exact values (the `price` type is fixed-point, [spec](https://github.com/tradeglot/glot-spec/blob/main/spec/glot-spec-1.0.md) §4.4). A reader converts with `price = value × 10^-priceScale`.

Bar times must be whole milliseconds, because the VM's `time` is in milliseconds ([`data-and-trading.md`](https://github.com/tradeglot/glot-spec/blob/main/spec/stdlib/data-and-trading.md) §1.1). Intraday bars anchor at 00:00 UTC; `D1`, `W1` and `MN1` anchor to the manifest `timeZone`.

## 3. Tick columns

| Column | Parquet type | Required | Meaning |
| --- | --- | --- | --- |
| `time` | INT64, TIMESTAMP(NANOS, UTC) | Yes | Tick time; the VM truncates to milliseconds and keeps file order for equal times |
| `bid`, `ask` | INT64 | Yes for `bid` basis | Scaled prices; `ask` is never below `bid` |
| `last` | INT64 | Yes for `last` basis | Scaled last traded price |
| `volume` | DOUBLE | No | Unitless |

A column that the basis does not require may be left out or hold nulls.

## 4. Manifest

`manifest.json` validates against [manifest.schema.json](../schema/manifest.schema.json). It holds: format version (`glot-candle-format/1.0`), dataset id and version, data license and source, one entry per symbol (canonical symbol, `priceBasis` `bid` or `last`, `volumeKind`, `priceScale`, `tickSize`, `contractSize`, `currency`, `session` string in the Glot session syntax, `timeZone`, `adjustment`), and one entry per file (path, symbol, kind `bars` or `ticks`, `timeframe` for bars, SHA-256, row count, first and last time in Unix milliseconds).

`datasetHash` is `sha256:` and the SHA-256 (lower-case hex) of the RFC 8785 canonical JSON of `{"files": <files>, "symbols": <symbols>}`, the two arrays as they stand in the manifest. It goes into the run contract of the Glot Engine Protocol (§8), so a backtest names the exact data it used.

## 5. Licenses

`license` is required. The tools and the standard are open; the data is only as free as its source allows. Bundled sample datasets use licenses that allow redistribution; user-imported data is marked `LicenseRef-user-import` and is never uploaded by Glot Studio. Recordings of exchange feeds carry the exchange's terms.

## 6. CSV interchange

For import and export, a CSV with a header row uses the same column names. Prices in CSV are decimal strings in international format without thousands separators (`4116.40`), times are ISO 8601 UTC (`2026-01-02T00:00:00Z`) or Unix milliseconds. MT5 history export columns (`<DATE> <TIME> <OPEN> ...`) are mapped by the importer (Engine Protocol `data/import`) and the user confirms the time zone of the source.

Binance public kline files (12 columns, open time in Unix milliseconds or, in newer spot files, microseconds) are mapped by the reference library (`--input-format binance`): open time becomes `time`, the base-asset volume becomes `volume` with `volumeKind` `real`, and the trade count becomes `tick_count`. Their price basis is `last`.

## 7. Versions

`format` in the manifest names the version. 1.x only adds optional columns, optional manifest fields and new enum values, and never changes a path or the meaning of a column; anything else is 2.0. A reader ignores columns it does not know. A manifest with a field that the reader's schema does not know was written for a later 1.x: the reader says so instead of guessing.

Decided for 1.0:

- **Scaled integers, not DECIMAL or DOUBLE.** INT64 reads the same in every Parquet library, the browser included, and compresses well; the scale is one number per symbol in the manifest.
- **Paths from the canonical symbol**, so a reader finds a file without opening the manifest.
- **Years for bars, months for ticks**, so an update rewrites one small file.
- **`datasetHash` over `files` and `symbols`.** `files` covers the stored rows through their hashes; `symbols` covers how they are read (`priceScale`, `priceBasis`, `timeZone`), so two datasets with the same hash give the same bars. A changed license text or source note does not change the hash.
