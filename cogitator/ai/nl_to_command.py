"""NL-to-command helper used by the NLOverlay widget."""

from __future__ import annotations

from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from cogitator.ai.client import GeminiClient, NLCommandResult


async def translate(
    client: "GeminiClient",
    natural_language: str,
    cwd: str,
    history: list[str],
) -> "NLCommandResult":
    return await client.nl_to_command(natural_language, cwd=cwd, shell_history=history)
