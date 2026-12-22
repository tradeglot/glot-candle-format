# SPDX-License-Identifier: Apache-2.0
"""Reference reader and writer for Glot Candle Format 1.0."""
from .bars import read_bars, write_bars
from .dataset import build_dataset, build_tick_dataset, check_dataset
from .manifest import canonical_json, dataset_hash, validate_manifest
from .paths import bar_file_path, symbol_path, tick_file_path
from .prices import from_scaled, to_scaled
from .ticks import read_ticks, write_ticks

FORMAT = "glot-candle-format/1.0"
__all__ = [
    "FORMAT", "bar_file_path", "build_dataset", "build_tick_dataset", "canonical_json",
    "check_dataset", "dataset_hash", "from_scaled", "read_bars", "read_ticks", "symbol_path",
    "tick_file_path", "to_scaled", "validate_manifest", "write_bars", "write_ticks",
]
