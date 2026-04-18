"""Built-in plugin: makes file paths in output clickable — opens in $EDITOR."""

from __future__ import annotations

import os
import re
import subprocess
from typing import TYPE_CHECKING

from cogitator.plugins.base import CogitatorPlugin, PluginMetadata

if TYPE_CHECKING:
    from cogitator.pty.screen import CommandBoundary

# Match absolute paths and common relative patterns
PATH_RE = re.compile(
    r"(?:^|(?<=\s))(/[^\s:]+|\.{1,2}/[^\s:]+)"
)


class PathOpenerPlugin(CogitatorPlugin):
    """Scans command output for file system paths.

    Detected paths are passed back to the UI so CommandBlock can render
    them as clickable links that open the file in $EDITOR or $VISUAL.
    """

    metadata = PluginMetadata(
        name="path-opener",
        version="1.0.0",
        author="Cogitator Fabricae",
        description="Makes file paths clickable — opens in $EDITOR.",
    )

    async def on_command_completed(self, boundary: "CommandBoundary") -> None:
        if not boundary.output_text:
            return
        paths = PATH_RE.findall(boundary.output_text)
        existing = [p for p in paths if os.path.exists(p)]
        if existing and self._app_context:
            self._app_context.emit_utterance(
                f"++SEMANTIC LINK++ {len(existing)} file path(s) detected. "
                "Click to open in sanctified editor.",
                "info",
            )

    @staticmethod
    def open_path(path: str) -> None:
        editor = os.environ.get("VISUAL") or os.environ.get("EDITOR") or "nano"
        subprocess.Popen([editor, path])
