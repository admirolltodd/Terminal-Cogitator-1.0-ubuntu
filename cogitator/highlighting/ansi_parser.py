"""Strip ANSI escape codes from text and map to Rich markup."""

from __future__ import annotations

import re

from rich.text import Text

_ANSI_ESCAPE = re.compile(r"\x1b(?:[@-Z\\-_]|\[[0-?]*[ -/]*[@-~]|\][^\x07]*\x07)")


def strip_ansi(text: str) -> str:
    return _ANSI_ESCAPE.sub("", text)


def ansi_to_rich(text: str) -> Text:
    """Convert ANSI-escaped text to a Rich Text object preserving basic colors."""
    # For now, strip ANSI and return plain text.
    # A full ANSI→Rich parser could be implemented with pyte's color mapping.
    return Text(strip_ansi(text))
