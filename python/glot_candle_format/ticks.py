# SPDX-License-Identifier: Apache-2.0
"""Tick files (spec §3): Parquet, one calendar month, sorted by time; equal times keep their order."""
from decimal import Decimal
from pathlib import Path

import pyarrow as pa
import pyarrow.parquet as pq

from .bars import NS_PER_MS
from .prices import from_scaled, to_scaled

TICK_PRICES = ("bid", "ask", "last")
REQUIRED = {"bid": ("bid", "ask"), "last": ("last",)}


def tick_ns(row: dict) -> int:
    """Time of a tick in Unix nanoseconds: `time_ns` when given, else `time` (Unix ms)."""
    return row["time_ns"] if "time_ns" in row else row["time"] * NS_PER_MS


def check_ticks(rows: list[dict], price_basis: str) -> None:
    """Raises ValueError on times that go back, a missing price of the basis, or ask below bid."""
    last = None
    for i, r in enumerate(rows):
        t = tick_ns(r)
        if last is not None and t < last:
            raise ValueError(f"row {i}: time {t} is before {last} (sorted by time)")
        last = t
        missing = [c for c in REQUIRED[price_basis] if r.get(c) is None]
        if missing:
            raise ValueError(f"row {i}: `{price_basis}` basis needs {', '.join(missing)}")
        bid, ask = r.get("bid"), r.get("ask")
        if bid is not None and ask is not None and Decimal(str(ask)) < Decimal(str(bid)):
            raise ValueError(f"row {i}: ask {ask} is below bid {bid}")


def write_ticks(path: Path, rows: list[dict], price_scale: int, price_basis: str = "bid") -> int:
    """Writes ticks. Each row: `time` (Unix ms UTC) or `time_ns` (Unix ns UTC), `bid` and `ask`
    or `last` (decimal strings), optional `volume` (number). Returns the number of rows written."""
    check_ticks(rows, price_basis)
    needed = REQUIRED[price_basis]
    prices = [c for c in TICK_PRICES if c in needed or any(r.get(c) is not None for r in rows)]
    fields = [pa.field("time", pa.timestamp("ns", tz="UTC"), nullable=False)]
    fields += [pa.field(c, pa.int64(), nullable=c not in needed) for c in prices]
    cols: dict[str, list] = {"time": [tick_ns(r) for r in rows]}
    for c in prices:
        cols[c] = [None if r.get(c) is None else to_scaled(r[c], price_scale) for r in rows]
    if any(r.get("volume") is not None for r in rows):
        fields.append(pa.field("volume", pa.float64()))
        cols["volume"] = [None if r.get("volume") is None else float(r["volume"]) for r in rows]
    path.parent.mkdir(parents=True, exist_ok=True)
    pq.write_table(pa.Table.from_pydict(cols, schema=pa.schema(fields)), path)
    return len(rows)


def read_ticks(path: Path, price_scale: int) -> list[dict]:
    """Reads ticks back in file order: `time` in Unix ms (truncated, as Glot programs see it),
    `time_ns` exact, prices as exact Decimals. Absent values are left out."""
    table = pq.read_table(path)
    times = table.column("time").cast(pa.int64()).to_pylist()
    out = []
    for ns, r in zip(times, table.drop_columns(["time"]).to_pylist()):
        row = {"time": ns // NS_PER_MS, "time_ns": ns}
        row.update({c: from_scaled(r[c], price_scale) for c in TICK_PRICES if r.get(c) is not None})
        if r.get("volume") is not None:
            row["volume"] = r["volume"]
        out.append(row)
    return out
