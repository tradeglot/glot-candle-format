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


BINANCE_KLINE_COLUMNS = ("open_time", "open", "high", "low", "close", "volume", "close_time",
                         "quote_volume", "count", "taker_buy_volume", "taker_buy_quote_volume",
                         "ignore")


def _binance_time(text: str) -> int:
    """Binance kline open time -> Unix milliseconds. Spot files from 2025 on use microseconds."""
    value = int(text.strip())
    return value // 1000 if value >= 10**14 else value


def read_binance_klines(text: str) -> list[dict]:
    """Bars from a Binance public kline CSV (the files at data.binance.vision, or REST klines
    saved as CSV): 12 columns, with or without a header row. Volume is the base-asset volume
    (real volume); `count` becomes `tick_count`. Prices stay decimal strings."""
    rows = []
    for rec in csv.reader(io.StringIO(text)):
        if not rec or not rec[0].strip():
            continue
        if not rec[0].strip().isdigit():  # header row
            continue
        if len(rec) < 9:
            raise ValueError(f"expected 12 Binance kline columns, got {len(rec)}: {rec!r}")
        row = {"time": _binance_time(rec[0]), "volume": float(rec[5])}
        for i, c in enumerate(("open", "high", "low", "close"), start=1):
            row[c] = rec[i].strip()
        row["tick_count"] = int(rec[8])
        rows.append(row)
    return rows
