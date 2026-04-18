"""IntelliSense autocomplete — shell history + man page + Gemini AI."""

from __future__ import annotations

import asyncio
import subprocess
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from cogitator.ai.client import AutocompleteItem, GeminiClient


def get_man_context(command: str) -> str | None:
    """Extract a brief synopsis from the man page for the given command."""
    try:
        result = subprocess.run(
            ["man", "-P", "cat", command.split()[0]],
            capture_output=True,
            text=True,
            timeout=3,
        )
        if result.returncode == 0:
            # Return first 500 chars of man page text
            return result.stdout[:500]
    except (subprocess.TimeoutExpired, FileNotFoundError):
        pass
    return None


async def get_completions(
    partial: str,
    cwd: str,
    client: "GeminiClient | None",
) -> list["AutocompleteItem"]:
    """Get completions for a partial command using Gemini AI."""
    if not client or len(partial) < 3:
        return []

    man_context = await asyncio.get_event_loop().run_in_executor(
        None, get_man_context, partial
    )

    return await client.autocomplete(
        partial_command=partial,
        cwd=cwd,
        man_page_context=man_context,
    )
