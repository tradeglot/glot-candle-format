# SPDX-License-Identifier: Apache-2.0
"""Dataset paths from canonical symbols (spec §1)."""
import re

CLASSES = {"FX", "CR", "EQ", "IX", "CM", "FU", "BD"}
TIMEFRAME_RE = re.compile(r"^(M|H|D|W|MN)[1-9][0-9]*$")


def symbol_path(symbol: str) -> str:
    """`TG:FX:XAUUSD` -> `FX/XAUUSD`; `TG:EQ:US:AAPL` -> `EQ/US/AAPL`."""
    parts = symbol.split(":")
    if len(parts) < 3 or parts[0] != "TG" or parts[1] not in CLASSES or not all(parts):
        raise ValueError(f"not a canonical symbol: {symbol!r}")
    return "/".join(parts[1:])


def bar_file_path(symbol: str, timeframe: str, year: int) -> str:
    """Path of one calendar year of bars. Only M1 and above are stored."""
    if not TIMEFRAME_RE.match(timeframe):
        raise ValueError(f"not a stored timeframe: {timeframe!r}")
    return f"{symbol_path(symbol)}/{timeframe}/{year:04d}.parquet"


def tick_file_path(symbol: str, year: int, month: int) -> str:
    """Path of one calendar month of ticks."""
    if not 1 <= month <= 12:
        raise ValueError(f"month out of range: {month}")
    return f"{symbol_path(symbol)}/ticks/{year:04d}-{month:02d}.parquet"
