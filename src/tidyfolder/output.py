"""Small helpers for coloured terminal output, with no third-party dependencies."""

from __future__ import annotations

import os
import sys
from typing import TextIO

COLORS = {
    "green": "32",
    "yellow": "33",
    "red": "31",
    "cyan": "36",
    "dim": "2",
    "bold": "1",
}


def _enable_windows_ansi() -> None:
    """Turn on ANSI escape codes in the classic Windows console (best effort)."""
    try:
        import ctypes

        kernel32 = ctypes.windll.kernel32  # type: ignore[attr-defined]
        handle = kernel32.GetStdHandle(-11)  # STD_OUTPUT_HANDLE
        mode = ctypes.c_uint32()
        if kernel32.GetConsoleMode(handle, ctypes.byref(mode)):
            kernel32.SetConsoleMode(handle, mode.value | 0x0004)  # VIRTUAL_TERMINAL_PROCESSING
    except Exception:  # noqa: BLE001 - colour is a nicety, never a reason to crash
        pass


def color_wanted(stream: TextIO, no_color_flag: bool = False) -> bool:
    """Colour only real terminals, and respect --no-color and https://no-color.org."""
    if no_color_flag or os.environ.get("NO_COLOR"):
        return False
    return hasattr(stream, "isatty") and stream.isatty()


class Painter:
    """Wraps text in ANSI colour codes when colour is enabled, otherwise returns it unchanged."""

    def __init__(self, enabled: bool) -> None:
        self.enabled = enabled
        if enabled and sys.platform == "win32":
            _enable_windows_ansi()

    def __call__(self, text: str, *styles: str) -> str:
        if not self.enabled or not styles:
            return text
        codes = ";".join(COLORS[s] for s in styles)
        return f"\033[{codes}m{text}\033[0m"


def format_size(size: float) -> str:
    """1536 -> '1.5 KB'. Uses 1024 per step, like the config file sizes."""
    for unit in ("B", "KB", "MB", "GB", "TB"):
        if size < 1024 or unit == "TB":
            return f"{size:.0f} {unit}" if unit == "B" else f"{size:.1f} {unit}"
        size /= 1024
    raise AssertionError("unreachable")
