# glot-candle-format: rules for AI agents and developers

Open Glot Candle Format (TradeGlot Standard TGS-8): the spec, the manifest JSON Schema, an example dataset and the Python reference library.

## Commands
| Task | Command |
| --- | --- |
| Check before reporting done | `just check` (tests, repository checks) |
| Test one case | `python3 -m pytest -k round_trip` |
| Check a dataset folder | `cd python && python3 -m glot_candle_format check ../examples/synthetic-gold` |
| Dependencies | `pip install "pyarrow>=19" "jsonschema>=4.23" "pytest>=8"` |

## Module map
| Path | Responsibility | May depend on |
| --- | --- | --- |
| `spec/` | The specification (CC BY 4.0) | none |
| `schema/` | `manifest.schema.json` | none |
| `python/glot_candle_format/paths.py`, `prices.py` | Canonical symbol paths; exact scaled prices | none |
| `python/glot_candle_format/manifest.py` | Schema validation, RFC 8785 canonical JSON, `datasetHash` | jsonschema |
| `python/glot_candle_format/bars.py`, `ticks.py`, `csv_io.py` | Parquet bar and tick files; CSV interchange | pyarrow |
| `python/glot_candle_format/dataset.py`, `__main__.py` | Build and check whole datasets; command line | the modules above |

## Rules
- 1.0 is released: 1.x only adds (spec §7), and every change goes in `CHANGELOG.md`.
- Spec, schema and library change together; the example dataset must keep checking clean.
- Prices never pass through floats: decimal strings in, scaled integers stored, `Decimal` out.
- Example data is synthetic and says so; never commit market data without a license that allows it.
- Public repository rules: no internal paths, records or plan details (`python3 scripts/check_public.py`).
- Files under 400 lines; functions under ~80 lines. Docs, comments and commits in US English.
- Do not read `examples/**/*.parquet` (binary).
