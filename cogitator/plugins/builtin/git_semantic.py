"""Built-in plugin: makes git SHA hashes in output clickable."""

from __future__ import annotations

import re
from typing import TYPE_CHECKING

from cogitator.plugins.base import CogitatorPlugin, PluginMetadata

if TYPE_CHECKING:
    from cogitator.pty.screen import CommandBoundary

SHA_RE = re.compile(r"\b([0-9a-f]{7,40})\b")
GIT_COMMANDS = {"git", "gh", "hub"}


class GitSemanticPlugin(CogitatorPlugin):
    """Detects git SHA hashes in command output and marks them for clickability.

    When a SHA is clicked in a CommandBlock, a *Cogitator* git show overlay
    is displayed via the app's cogitator oracle widget.
    """

    metadata = PluginMetadata(
        name="git-semantic",
        version="1.0.0",
        author="Cogitator Fabricae",
        description="Makes git SHAs clickable — shows commit details in overlay.",
    )

    async def on_command_completed(self, boundary: "CommandBoundary") -> None:
        if not boundary.output_text:
            return
        cmd_root = boundary.command_text.split()[0] if boundary.command_text else ""
        shas = SHA_RE.findall(boundary.output_text)
        if shas and self._app_context:
            self._app_context.emit_utterance(
                f"++SEMANTIC LINK++ {len(shas)} git hash(es) detected. "
                "Click to inspect commit data.",
                "info",
            )
