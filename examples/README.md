# Examples

`synthetic-gold/` is a complete dataset: one day of 15-minute bars for `TG:FX:XAUUSD` in `FX/XAUUSD/M15/2025.parquet` plus its `manifest.json` with real file hashes and `datasetHash`.

The prices are a synthetic random walk made for this example. They are not market data and say nothing about any market. License: CC0-1.0.

Check it with the reference library:

```bash
cd python && python3 -m glot_candle_format check ../examples/synthetic-gold
```
