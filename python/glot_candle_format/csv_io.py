# SPDX-License-Identifier: Apache-2.0
"""CSV interchange (spec §6): header row with the column names, decimal string prices,
ISO 8601 UTC or Unix millisecond times."""
import csv
import io
from datetime import datetime, timezone


def parse_time(text: str) -> int:
    text = text.strip()
    if text.isdigit():
        return int(text)
    dt = datetime.fromisoformat(text.replace("Z", "+00:00"))
    if dt.tzinfo is None:
        raise ValueError(f"time without a zone: {text!r}; use UTC (Z) or Unix milliseconds")
    return int(dt.astimezone(timezone.utc).timestamp() * 1000)


def read_csv_ticks(text: str) -> list[dict]:
    """Ticks with the columns of spec §3; empty cells are absent values."""
    rows = []
    for rec in csv.DictReader(io.StringIO(text)):
        row: dict = {"time": parse_time(rec["time"])}
        for c in ("bid", "ask", "last"):
            if (rec.get(c) or "").strip():
                row[c] = rec[c].strip()
        if (rec.get("volume") or "").strip():
            row["volume"] = float(rec["volume"])
        rows.append(row)
    return rows


def read_csv_bars(text: str) -> list[dict]:
    rows = []
    for rec in csv.DictReader(io.StringIO(text)):
        row = {"time": parse_time(rec["time"]), "volume": float(rec.get("volume") or 0)}
        for c in ("open", "high", "low", "close"):
            row[c] = rec[c].strip()
        for c in ("tick_count", "spread_close", "spread_avg", "spread_max"):
            if rec.get(c):
                row[c] = int(rec[c])
        rows.append(row)
    return rows
