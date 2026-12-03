# SPDX-License-Identifier: Apache-2.0
from decimal import Decimal

import pytest

from glot_candle_format import bar_file_path, from_scaled, symbol_path, tick_file_path, to_scaled


def test_symbol_paths():
    assert symbol_path("TG:FX:XAUUSD") == "FX/XAUUSD"
    assert symbol_path("TG:EQ:US:AAPL") == "EQ/US/AAPL"
    assert bar_file_path("TG:FX:XAUUSD", "M15", 2024) == "FX/XAUUSD/M15/2024.parquet"
    assert tick_file_path("TG:CR:BTCUSDT", 2025, 3) == "CR/BTCUSDT/ticks/2025-03.parquet"


@pytest.mark.parametrize("bad", ["XAUUSD", "TG:ZZ:XAUUSD", "TG:FX:", "MT:FX:XAUUSD"])
def test_symbol_path_refuses_non_canonical(bad):
    with pytest.raises(ValueError):
        symbol_path(bad)


def test_scaled_prices_are_exact():
    assert to_scaled("4116.40", 2) == 411640
    assert to_scaled("4116.4", 2) == 411640
    assert from_scaled(411640, 2) == Decimal("4116.40")
    assert str(from_scaled(411640, 2)) == "4116.40"
    assert to_scaled("1.08345", 5) == 108345


@pytest.mark.parametrize("bad", ["4,116.40", "4116.405", "abc", 4116.4])
def test_scaled_prices_refuse_rounding_and_separators(bad):
    with pytest.raises(ValueError):
        to_scaled(bad, 2)
