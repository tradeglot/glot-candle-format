# SPDX-License-Identifier: Apache-2.0
"""Bar files (spec §2): Parquet, one calendar year, sorted by open time, no duplicates."""
from decimal import Decimal
from pathlib import Path

import pyarrow as pa
import pyarrow.parquet as pq

from .prices import from_scaled, to_scaled

PRICE_COLUMNS = ("open", "high", "low", "close")
OPTIONAL_INT = {"tick_count": pa.int32(), "spread_close": pa.int64(), "spread_avg": pa.int64(),
                "spread_max": pa.int64()}
NS_PER_MS = 1_000_000


def _schema(optional: list[str]) -> pa.Schema:
    fields = [pa.field("time", pa.timestamp("ns", tz="UTC"), nullable=False)]
    fields += [pa.field(c, pa.int64(), nullable=False) for c in PRICE_COLUMNS]
    fields.append(pa.field("volume", pa.float64(), nullable=False))
    fields += [pa.field(c, OPTIONAL_INT[c]) for c in optional]
    return pa.schema(fields)


def check_bars(rows: list[dict]) -> None:
    """Raises ValueError on unsorted or duplicate times and on impossible OHLC values."""
    last = None
    for i, r in enumerate(rows):
        t = r["time"]
        if last is not None and t <= last:
            raise ValueError(f"row {i}: time {t} is not after {last} (sorted, no duplicates)")
        last = t
        o, h, lo, c = (Decimal(str(r[k])) for k in PRICE_COLUMNS)
        if h < max(o, c, lo) or lo > min(o, c, h):
            raise ValueError(f"row {i}: high/low do not contain open and close")


def write_bars(path: Path, rows: list[dict], price_scale: int) -> int:
    """Writes bars. Each row: `time` (Unix ms UTC, bar open), `open` `high` `low` `close`
    (decimal strings), `volume` (number), optional `tick_count` and `spread_*` (scaled ints).
    Returns the number of rows written."""
    check_bars(rows)
    optional = [c for c in OPTIONAL_INT if any(c in r for r in rows)]
    cols: dict[str, list] = {"time": [r["time"] * NS_PER_MS for r in rows]}
    for c in PRICE_COLUMNS:
        cols[c] = [to_scaled(r[c], price_scale) for r in rows]
    cols["volume"] = [float(r["volume"]) for r in rows]
    for c in optional:
        cols[c] = [r.get(c) for r in rows]
    path.parent.mkdir(parents=True, exist_ok=True)
    pq.write_table(pa.Table.from_pydict(cols, schema=_schema(optional)), path)
    return len(rows)


def read_bars(path: Path, price_scale: int) -> list[dict]:
    """Reads bars back: `time` in Unix ms, prices as exact Decimals, other columns as stored."""
    table = pq.read_table(path)
    out = []
    for r in table.to_pylist():
        ns = int(pa.scalar(r["time"], pa.timestamp("ns", tz="UTC")).value)
        if ns % NS_PER_MS:
            raise ValueError("bar times must be whole milliseconds")
        row = {"time": ns // NS_PER_MS}
        row.update({c: from_scaled(r[c], price_scale) for c in PRICE_COLUMNS})
        row["volume"] = r["volume"]
        row.update({c: r[c] for c in OPTIONAL_INT if c in r and r[c] is not None})
        out.append(row)
    return out
