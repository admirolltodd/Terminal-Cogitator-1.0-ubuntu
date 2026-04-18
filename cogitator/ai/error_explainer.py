"""Error explanation helper — wraps GeminiClient for error analysis."""

from __future__ import annotations

from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from cogitator.ai.client import ErrorExplanation, GeminiClient
    from cogitator.pty.screen import CommandBoundary


async def explain_boundary(
    client: "GeminiClient",
    boundary: "CommandBoundary",
) -> "ErrorExplanation":
    return await client.explain_error(
        command=boundary.command_text,
        output=boundary.output_text,
        exit_code=boundary.exit_code,
        cwd=boundary.cwd,
    )
