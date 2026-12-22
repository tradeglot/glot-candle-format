# Changelog

The format follows the versioning rule of the [spec](spec/glot-candle-format-1.0.md) §7: 1.x only adds.

## 1.0 (2026-12)

First stable version. Compared with draft 0.1:

- Layout, columns, manifest and `datasetHash` are fixed; the open questions of the draft are decided (spec §7).
- The manifest schema requires `timeframe` for bar files and refuses it for tick files, accepts only stored timeframes (`M1` and above), and refuses paths that could leave the dataset folder.
- `datasetHash` now covers `symbols` as well as `files`: with `files` alone, a changed `priceScale` would have changed every price under the same hash. Hashes made with draft 0.1 must be computed again.
- Files are placed by the UTC time of their rows, also for daily and longer bars that anchor to another zone.
- Reference library: ticks (`write_ticks`, `read_ticks`, `build_tick_dataset`, `read_csv_ticks`, `build --ticks`), and `check_dataset` also checks order, OHLC values, bid and ask, and that every file holds the rows its name says.
